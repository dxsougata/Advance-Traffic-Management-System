import os
import sys
import numpy as np
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import json
import time
import traci
from tensorflow import keras
from contextlib import asynccontextmanager

# ==============================
# SUMO Setup
# ==============================
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    raise EnvironmentError("Please declare the environment variable 'SUMO_HOME'")

SUMO_BINARY = "sumo-gui" 
SUMO_CONFIG = "mlsumo.sumocfg"

TLS_ID = "Node2"
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-WB-0", "Node2-3-WB-1", "Node2-5-NB-0", "Node2-5-NB-1"]
LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-WB_0", "Node2-3-WB_1", "Node2-5-NB_0", "Node2-5-NB_1"]

# Load the trained model
try:
    DQN_MODEL = keras.models.load_model("trained_dqn_model.h5")
    print("✅ Successfully loaded trained_dqn_model.h5")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    DQN_MODEL = None

# ==============================
# FastAPI App
# ==============================
# Define a lifespan context manager to handle startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Starting SUMO simulation...")
    try:
        traci.start([SUMO_BINARY, "-c", SUMO_CONFIG, "--no-step-log", "true", 
                     "--time-to-teleport", "-1", "--step-length", "1"])
        print("✅ SUMO simulation started successfully.")
        yield
    finally:
        print("🛑 Shutting down SUMO simulation...")
        traci.close()
        print("✅ SUMO simulation closed.")

app = FastAPI(lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Utility functions
def safe_get(func, *args, default=0):
    try:
        result = func(*args)
        return result if result is not None else default
    except traci.TraCIException:
        return default

def get_state():
    queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
    waits  = [safe_get(traci.lane.getWaitingTime, l) for l in LANES]
    halts  = [safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in DETECTORS]
    speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS]
    try:
        phase = traci.trafficlight.getPhase(TLS_ID)
    except traci.TraCIException:
        phase = 0
    
    queues = [min(q/20.0, 1.0) for q in queues]
    waits = [min(w/300.0, 1.0) for w in waits]
    halts = [min(h/15.0, 1.0) for h in halts]
    speeds = [s/50.0 for s in speeds]
    phase_norm = phase / 3.0
    
    return np.array(queues + waits + halts + speeds + [phase_norm], dtype=np.float32)

def get_traffic_data():
    """Gathers real-time traffic data from SUMO and formats it for the dashboard."""
    data = {}
    try:
        queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
        speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS]
        
        total_vehicles = sum(queues)
        average_speed = sum(s for s in speeds if s > 0) / len([s for s in speeds if s > 0]) if any(s > 0 for s in speeds) else 0
        
        if total_vehicles > 10:
            status = 'High'
        elif total_vehicles > 5:
            status = 'Medium'
        else:
            status = 'Low'

        current_phase = safe_get(traci.trafficlight.getPhase, TLS_ID)
        signals = {}
        if current_phase == 0: signals = {'EB': 'Green', 'NB': 'Red', 'WB': 'Red', 'SB': 'Red'}
        elif current_phase == 1: signals = {'EB': 'Red', 'NB': 'Green', 'WB': 'Red', 'SB': 'Red'}
        elif current_phase == 2: signals = {'EB': 'Red', 'NB': 'Red', 'WB': 'Green', 'SB': 'Red'}
        elif current_phase == 3: signals = {'EB': 'Red', 'NB': 'Red', 'WB': 'Red', 'SB': 'Green'}
        
        data[TLS_ID] = {
            "status": status,
            "vehicleCount": int(total_vehicles),
            "averageSpeed": round(average_speed * 3.6, 2),
            "signals": signals
        }
        
    except traci.TraCIException as e:
        print(f"TraCI Error: {e}")
        return {}
    
    return data

### The SSE Endpoint
@app.get("/status/stream")
async def traffic_stream():
    async def event_generator():
        action_duration = 10 
        action_counter = 0
        current_action = 0
        
        while True:
            try:
                if DQN_MODEL and action_counter == 0:
                    state = get_state()
                    q_values = DQN_MODEL.predict(np.array([state]), verbose=0)
                    current_action = np.argmax(q_values[0])
                    traci.trafficlight.setPhase(TLS_ID, current_action)
                
                traci.simulationStep()
                
                if traci.simulation.getMinExpectedNumber() == 0:
                    break
                
                traffic_data = get_traffic_data()
                
                yield f"data: {json.dumps(traffic_data)}\n\n"
                
                action_counter = (action_counter + 1) % action_duration
                
                time.sleep(1)

            except traci.TraCIException:
                break
            except Exception as e:
                print(f"❌ An error occurred: {e}")
                break
        
        print("🔌 SSE connection closed.")

    return StreamingResponse(event_generator(), media_type="text/event-stream")