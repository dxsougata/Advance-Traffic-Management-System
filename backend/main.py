from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
import os
import sys
# Import that works both as package (uvicorn backend.main:app) and as script (uvicorn main:app)
try:
    from .sumo_env import SumoEnvironment
except ImportError:
    from sumo_env import SumoEnvironment

# ==============================
# SUMO PATH
# ==============================
if "SUMO_HOME" in os.environ:
    tools_path = os.path.join(os.environ["SUMO_HOME"], "tools")
    if tools_path not in sys.path:
        sys.path.append(tools_path)
else:
    raise SystemExit("Please declare environment variable 'SUMO_HOME'")

import traci

app = FastAPI()

# CORS for frontend (adjust origins as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================
# INIT ENVIRONMENT
# ==============================
env = SumoEnvironment(sumo_cfg="mlsumo.sumocfg", step_length=0.1)

@app.on_event("startup")
def start_sumo():
    env.start(gui=False)

@app.on_event("shutdown")
def shutdown_sumo():
    env.close()

# ==============================
# STREAMING ENDPOINT
# ==============================
@app.get("/status/stream")
async def stream_traffic():
    async def event_generator():
        while True:
            try:
                state = env.get_state()
                action = 0  # placeholder for now
                next_state, reward, done = env.step(action)

                # Aggregate for frontend expected shape
                vehicle_counts = []
                speeds = []
                for det in env.detectors:
                    vc = traci.lanearea.getLastStepVehicleNumber(det)
                    sp = traci.lanearea.getLastStepMeanSpeed(det)
                    vehicle_counts.append(vc)
                    if sp >= 0:
                        speeds.append(sp)

                total_vehicle_count = int(sum(vehicle_counts))
                avg_speed_value = round(float(sum(speeds) / len(speeds)), 2) if speeds else 0.0

                # Simple congestion metric
                lane_capacity = 10
                congestion_per = (total_vehicle_count / max(1, lane_capacity * len(env.detectors))) * 100
                if congestion_per < 30:
                    status_level = "Low"
                elif congestion_per < 70:
                    status_level = "Medium"
                else:
                    status_level = "High"

                # Derive signals from current TLS phase
                try:
                    current_phase = traci.trafficlight.getPhase(getattr(env, "TLS_ID", ""))
                except Exception:
                    current_phase = 0

                # Group detectors by approach using ID substrings (EB vs SB)
                eb_detectors = [d for d in env.detectors if "-EB-" in d]
                sb_detectors = [d for d in env.detectors if "-SB-" in d]

                # Simple 2-phase plan assumption: even -> EB green, odd -> SB green
                eb_green = (current_phase % 2 == 0)
                sb_green = not eb_green

                signals = {}
                for d in eb_detectors:
                    signals[d] = "green" if eb_green else "red"
                for d in sb_detectors:
                    signals[d] = "green" if sb_green else "red"
                # Any other detectors default to red
                for d in env.detectors:
                    if d not in signals:
                        signals[d] = "red"

                # Wrap as intersection keyed object
                intersection_name = getattr(env, "TLS_ID", "Intersection")
                data = {
                    intersection_name: {
                        "status": status_level,
                        "vehicleCount": total_vehicle_count,
                        "averageSpeed": avg_speed_value,
                        "signals": signals,
                    }
                }

                yield f"data: {json.dumps(data)}\n\n"
                await asyncio.sleep(1)  # update every 1 second
            except Exception as e:
                print(f"⚠️ Streaming error: {e}")
                await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
