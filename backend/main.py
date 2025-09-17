# main.py
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import asyncio
import json
import numpy as np
import os
import sys
from sumo_env import SumoEnvironment
from dqn_agent import DQNAgent

# Ensure SUMO tools are on sys.path before importing traci
if "SUMO_HOME" in os.environ:
    tools_path = os.path.join(os.environ["SUMO_HOME"], "tools")
    if tools_path not in sys.path:
        sys.path.append(tools_path)
else:
    raise SystemExit("Please declare environment variable 'SUMO_HOME'")

import traci

app = FastAPI()

# Initialize environment
env = SumoEnvironment(sumo_cfg="mlsumo.sumocfg")
state_size = len(env.detectors) + 1  # queue lengths + phase
action_size = 2

# Load trained DQN
# Resolve model path relative to this file, but allow absolute paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "trained_dqn_model.h5")
if not os.path.exists(MODEL_PATH):
    raise SystemExit(f"Model file not found at '{MODEL_PATH}'. Place 'trained_dqn_model.h5' in 'backend/'.")
agent = DQNAgent(state_size, action_size, model_path=MODEL_PATH)

@app.on_event("startup")
def start_sumo():
    env.start(gui=False)

@app.on_event("shutdown")
def shutdown_sumo():
    env.close()

@app.get("/status/stream")
async def stream_traffic():
    async def event_generator():
        while True:
            # Get current state
            state = env.get_state().reshape(1, -1)
            # Choose action using DQN
            action = agent.choose_action(state)
            # Apply action in SUMO
            next_state, reward, done = env.step(action)

            # Prepare lane-level data for frontend
            lanes_data = {}
            for det in env.detectors:
                veh_count = traci.lanearea.getLastStepVehicleNumber(det)
                avg_speed = traci.lanearea.getLastStepMeanSpeed(det)
                congestion = min(100, int((veh_count / 10) * 100))
                if congestion < 30:
                    level = "Low"
                elif congestion < 70:
                    level = "Medium"
                else:
                    level = "High"
                lanes_data[det] = {
                    "vehicleCount": int(veh_count),
                    "averageSpeed": round(avg_speed, 2),
                    "status": level
                }

            # Prepare traffic light signals
            signals = {det: "green" if next_state[-1] % 2 == 0 else "red" for det in env.detectors}

            # Send JSON
            data = {
                "lanes": lanes_data,
                "signals": signals,
                "action": int(action),
                "reward": float(reward),
                "done": bool(done),
                "time": float(traci.simulation.getTime())
            }

            yield f"data: {json.dumps(data)}\n\n"

            await asyncio.sleep(1)  # 1-second delay for frontend

    return StreamingResponse(event_generator(), media_type="text/event-stream")
