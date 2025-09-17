from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
import os
import sys

# Import that works both as a package and as a script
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
# FASTAPI APP SETUP
# ==============================
app = FastAPI()

# Add CORS middleware to allow requests from your frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================
# SUMO ENVIRONMENT INITIALIZATION
# ==============================
# Initialize the SUMO environment once when the server starts
env = SumoEnvironment(sumo_cfg="mlsumo.sumocfg", step_length=0.1)


@app.on_event("startup")
def start_sumo():
    """Starts the SUMO simulation when the FastAPI server boots up."""
    env.start(gui=False) # Set gui=True if you want to see the simulation window

@app.on_event("shutdown")
def shutdown_sumo():
    """Closes the SUMO simulation when the FastAPI server shuts down."""
    env.close()

# ==============================
# REAL-TIME STREAMING ENDPOINT
# ==============================
@app.get("/status/stream")
async def stream_traffic():
    """
    This endpoint streams real-time traffic data using Server-Sent Events (SSE).
    """
    # Initialize counters for the timer-based traffic light logic
    step_counter = 0
    current_action = 0

    async def event_generator():
        nonlocal step_counter, current_action
        
        while True:
            try:
                # === DYNAMIC ACTION LOGIC ===
                # This block decides when to change the traffic light phase.
                # Here, we switch the light every 30 steps (approx. 30 seconds).
                if step_counter > 0 and step_counter % 30 == 0:
                    # Flip the action between 0 and 1
                    current_action = 1 - current_action
                
                # Advance the SUMO simulation with the current (potentially new) action
                next_state, reward, done = env.step(current_action)

                step_counter += 1
                
                # --- DATA GATHERING FROM SUMO ---
                # Aggregate vehicle counts and speeds from all detectors
                vehicle_counts = []
                speeds = []
                for det in env.detectors:
                    vc = traci.lanearea.getLastStepVehicleNumber(det)
                    sp = traci.lanearea.getLastStepMeanSpeed(det)
                    vehicle_counts.append(vc)
                    if sp >= 0: # Ensure speed is valid
                        speeds.append(sp)

                total_vehicle_count = int(sum(vehicle_counts))
                avg_speed_value = round(float(sum(speeds) / len(speeds)), 2) if speeds else 0.0

                # --- CONGESTION STATUS CALCULATION ---
                # Simple metric to determine the traffic status
                lane_capacity = 10 # An assumption, adjust as needed
                congestion_per = (total_vehicle_count / max(1, lane_capacity * len(env.detectors))) * 100
                if congestion_per < 10:
                    status_level = "Low"
                elif 10<= congestion_per < 70:
                    status_level = "Medium"
                else:
                    status_level = "High"

                # --- SIGNAL STATE DERIVATION ---
                # Determine current signal states based on the traffic light's phase
                try:
                    tls_id = getattr(env, "TLS_ID", "")
                    current_phase = traci.trafficlight.getPhase(tls_id)
                except Exception:
                    current_phase = 0

                # Simple 2-phase plan assumption: even phase -> EB green, odd phase -> SB green
                eb_green = (current_phase % 2 == 0)
                
                signals = {}
                for d in env.detectors:
                    if "-EB-" in d:
                        signals[d] = "green" if eb_green else "red"
                    elif "-SB-" in d:
                        signals[d] = "red" if eb_green else "green"
                    else: # Default for any other detectors
                        signals[d] = "red"

                # --- PREPARE AND SEND DATA ---
                # Format the data into the shape expected by the frontend
                intersection_name = getattr(env, "TLS_ID", "Intersection")
                data = {
                    intersection_name: {
                        "status": status_level,
                        "vehicleCount": total_vehicle_count,
                        "averageSpeed": avg_speed_value,
                        "signals": signals,
                    }
                }

                # Yield the data in SSE format
                yield f"data: {json.dumps(data)}\n\n"
                
                # Wait for 1 second before the next update
                await asyncio.sleep(0.3)

            except Exception as e:
                print(f"⚠️ Streaming error: {e}")
                # If an error occurs, wait before retrying
                await asyncio.sleep(0.3)

    return StreamingResponse(event_generator(), media_type="text/event-stream")