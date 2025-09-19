from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
import os
import sys
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model

# Import SUMO environment
try:
    from .sumo_env import SumoEnvironment
except ImportError:
    from sumo_env import SumoEnvironment

# ==============================
# SUMO PATH CONFIGURATION
# ==============================
if "SUMO_HOME" in os.environ:
    tools_path = os.path.join(os.environ["SUMO_HOME"], "tools")
    if tools_path not in sys.path:
        sys.path.append(tools_path)
else:
    raise SystemExit("Please declare the environment variable 'SUMO_HOME'")

import traci

# ==============================
# DQN MODEL CONFIGURATION
# ==============================
TLS_ID = "J2"
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-EB-0", "Node2-3-EB-1", "Node2-5-NB-0", "Node2-5-NB-1"]
LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-EB_0", "Node2-3-EB_1", "Node2-5-NB_0", "Node2-5-NB_1"]

STATE_SIZE = len(DETECTORS)*4 + 1  # queues, waits, halts, speeds + current phase
ACTION_SIZE = 4
ACTION_DURATION = 10  # seconds per phase

MODEL_PATH = "trained_dqn_model.h5"

# Fix for metrics deserialization issue
try:
    trained_model = load_model(
        MODEL_PATH,
        compile=False,
        custom_objects={"mse": tf.keras.losses.MeanSquaredError}
    )
    print(f"✅ Loaded trained DQN model from {MODEL_PATH}")
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    trained_model = None

# ==============================
# Helper functions
# ==============================
def safe_get(func, *args, default=0):
    try:
        result = func(*args)
        return result if result is not None else default
    except traci.TraCIException:
        return default

def get_dqn_state():
    queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
    waits = [safe_get(traci.lane.getWaitingTime, l) for l in LANES]
    halts = [safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in DETECTORS]
    speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS]

    try:
        phase = traci.trafficlight.getPhase(TLS_ID)
    except traci.TraCIException:
        phase = 0

    queues = [min(q/20.0, 1.0) for q in queues]
    waits = [min(w/300.0, 1.0) for w in waits]
    halts = [min(h/15.0, 1.0) for h in halts]
    speeds = [s/50.0 for s in speeds]
    phase_norm = phase / (ACTION_SIZE - 1)

    return np.array(queues + waits + halts + speeds + [phase_norm], dtype=np.float32)

def get_dqn_action():
    if trained_model is None:
        return 0
    try:
        state = np.expand_dims(get_dqn_state(), axis=0)
        q_values = trained_model.predict(state, verbose=0)
        return int(np.argmax(q_values[0]))
    except Exception as e:
        print(f"❌ Error getting DQN action: {e}")
        return 0

def apply_dqn_action(action):
    try:
        current_phase = traci.trafficlight.getPhase(TLS_ID)
        if current_phase != action:
            traci.trafficlight.setPhase(TLS_ID, action)
    except traci.TraCIException as e:
        print(f"❌ Error applying action: {e}")

# ==============================
# FastAPI setup
# ==============================
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================
# SUMO environment
# ==============================
sumo_started = False
def start_sumo_simulation():
    global sumo_started
    if not sumo_started:
        try:
            traci.start([
                "sumo-gui", "-c", "mlsumo.sumocfg",
                "--no-step-log", "true",
                "--time-to-teleport", "300",
                "--step-length", "0.8",
                "--start",
                "--no-warnings"
            ])
            sumo_started = True
            print("🚦 SUMO simulation started")
        except Exception as e:
            print(f"❌ Failed to start SUMO: {e}")

@app.on_event("startup")
def startup_event():
    start_sumo_simulation()

@app.on_event("shutdown")
def shutdown_event():
    global sumo_started
    if sumo_started:
        traci.close()
        sumo_started = False
        print("🛑 SUMO simulation closed")
        
# A new mapping to translate phases to human-readable signal states
# Note: The lanes are assumed to be "North-South" and "East-West"
# based on common intersection layouts.
PHASE_LANES_MAP = {
    0: {"North-South": "green", "East-West": "red"},
    1: {"North-South": "yellow", "East-West": "red"},
    2: {"North-South": "red", "East-West": "green"},
    3: {"North-South": "red", "East-West": "yellow"},
}

# ==============================
# Streaming endpoint
# ==============================
@app.get("/status/stream")
async def stream_traffic():
    global sumo_started
    if not sumo_started:
        start_sumo_simulation()

    step_counter = 0
    action_counter = 0
    current_action = 0
    last_reward = 0

    async def event_generator():
        nonlocal step_counter, action_counter, current_action, last_reward
        while True:
            try:
                # Restart simulation if no vehicles
                min_expected = safe_get(traci.simulation.getMinExpectedNumber)
                if min_expected == 0:
                    traci.close()
                    start_sumo_simulation()
                    step_counter = action_counter = 0

                # Update DQN action
                if action_counter >= ACTION_DURATION or action_counter == 0:
                    current_action = get_dqn_action()
                    apply_dqn_action(current_action)
                    action_counter = 0

                # Step SUMO
                traci.simulationStep()
                step_counter += 1
                action_counter += 1

                # Gather metrics
                vehicle_counts = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
                speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS if safe_get(traci.lanearea.getLastStepMeanSpeed, d) >=0]
                total_vehicle_count = int(sum(vehicle_counts))
                avg_speed_value = round(float(sum(speeds)/len(speeds)),2) if speeds else 0.0
                status_level = "Low" if total_vehicle_count<10 else "Medium" if total_vehicle_count<40 else "High"

                # Get the signal states based on the current action (phase)
                current_signals = PHASE_LANES_MAP.get(current_action, {})

                data = {
                    f"Intersection_{TLS_ID}": {
                        "status": status_level,
                        "vehicleCount": total_vehicle_count,
                        "averageSpeed": avg_speed_value,
                        "currentPhase": int(current_action),
                        "signals": current_signals,  # Add the signals object here
                        "stepCounter": step_counter
                    }
                }

                yield f"data: {json.dumps(data)}\n\n"
                await asyncio.sleep(0.5)

            except Exception as e:
                print(f"⚠️ Streaming error: {e}")
                try:
                    traci.close()
                    sumo_started = False
                    start_sumo_simulation()
                except:
                    pass
                await asyncio.sleep(2.0)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# ==============================
# Status endpoint
# ==============================
@app.get("/status")
async def get_status():
    return {
        "sumo_connected": sumo_started,
        "dqn_model_loaded": trained_model is not None,
        "traffic_light_id": TLS_ID,
        "detectors": DETECTORS
    }