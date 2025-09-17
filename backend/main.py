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

                signals = {
                    det: ("green" if next_state[-1] % 2 == 0 else "red") for det in env.detectors
                }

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
