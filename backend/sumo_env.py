import os
import sys
import time
import random
import numpy as np

# ==============================
# SUMO PATH SETUP
# ==============================
if "SUMO_HOME" in os.environ:
    tools_path = os.path.join(os.environ["SUMO_HOME"], "tools")
    if tools_path not in sys.path:
        sys.path.append(tools_path)
else:
    raise SystemExit("Please declare environment variable 'SUMO_HOME'")

import traci
from sumolib import checkBinary


class SumoEnvironment:
    def __init__(self, sumo_cfg="mlsumo.sumocfg", step_length=0.1, max_steps=10000):
        self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        self.sumo_cfg = os.path.join(self.BASE_DIR, sumo_cfg)
        self.step_length = step_length
        self.max_steps = max_steps
        self.detectors = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1"]
        self.TLS_ID = "Node2"
        self.current_phase = 0
        self.step_count = 0
        self.sumo_running = False
        self.port = None

    # ==============================
    # START SUMO
    # ==============================
    def start(self, gui=False):
        if self.sumo_running:
            self.close()

        self.sumo_binary = checkBinary("sumo-gui" if gui else "sumo")
        print(f"🚦 Starting SUMO with config: {self.sumo_cfg}")

        try:
            traci.start([
                self.sumo_binary,
                "-c", self.sumo_cfg,
                "--step-length", str(self.step_length)
            ])
            self.sumo_running = True
            time.sleep(0.2)  # allow connection
            self.detectors = traci.lanearea.getIDList()
            print(f"📡 Detectors found: {self.detectors}")
        except Exception as e:
            self.sumo_running = False
            print(f"❌ Failed to start SUMO: {e}")
            raise

    # ==============================
    # CLOSE SUMO
    # ==============================
    def close(self):
        try:
            if traci.isLoaded():
                traci.close()
                print("🛑 SUMO closed.")
        except Exception as e:
            print(f"⚠️ Error closing SUMO: {e}")
        finally:
            self.sumo_running = False

    # ==============================
    # RESET SIMULATION
    # ==============================
    def reset(self, gui=False):
        self.close()
        self.step_count = 0
        self.start(gui=gui)
        return self.get_state()

    # ==============================
    # GET CURRENT STATE
    # ==============================
    def get_state(self):
        state = []
        for det in self.detectors:
            try:
                veh_count = traci.lanearea.getLastStepVehicleNumber(det)
            except traci.TraCIException:
                veh_count = 0
            state.append(veh_count)
        state.append(self.current_phase)
        return np.array(state, dtype=np.float32)

    # ==============================
    # STEP FUNCTION
    # ==============================
    def step(self, action: int):
        self.current_phase = action
        try:
            traci.trafficlight.setPhase(self.TLS_ID, action)
        except traci.TraCIException:
            print(f"⚠️ Could not set phase {action} on TLS {self.TLS_ID}")

        traci.simulationStep()
        self.step_count += 1

        total_queue = sum(
            traci.lanearea.getLastStepVehicleNumber(det) for det in self.detectors
        )
        reward = -float(total_queue)

        done = self.step_count >= self.max_steps or traci.simulation.getMinExpectedNumber() <= 0

        if done:
            next_state = self.reset()
        else:
            next_state = self.get_state()

        return next_state, reward, done
