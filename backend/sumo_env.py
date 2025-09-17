# sumo_env.py
import os
import sys
import numpy as np

# Ensure SUMO tools are available before importing traci
if "SUMO_HOME" in os.environ:
    tools = os.path.join(os.environ["SUMO_HOME"], "tools")
    if tools not in sys.path:
        sys.path.append(tools)
else:
    sys.exit("Please declare environment variable 'SUMO_HOME'")

import traci

class SumoEnvironment:
    def __init__(self, sumo_cfg="mlsumo.sumocfg", step_length=1):
        self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        self.PROJECT_ROOT = os.path.dirname(self.BASE_DIR)
        self.ML_DIR = os.path.join(self.PROJECT_ROOT, "ML")

        # Use ML config by default so that referenced files resolve correctly
        if os.path.isabs(sumo_cfg):
            self.sumo_cfg = sumo_cfg
        else:
            # Prefer ML folder when default name is used
            preferred_path = os.path.join(self.ML_DIR, sumo_cfg)
            fallback_path = os.path.join(self.BASE_DIR, sumo_cfg)
            self.sumo_cfg = preferred_path if os.path.exists(preferred_path) else fallback_path

        if not os.path.exists(self.sumo_cfg):
            raise SystemExit(f"SUMO config not found: '{self.sumo_cfg}'. Place '{sumo_cfg}' under 'ML/' or provide an absolute path.")
        self.step_length = step_length

        # Define detectors and traffic light IDs (same as eval.py)
        self.detectors = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1"]
        self.TLS_ID = "Node2"

        # SUMO tools path is configured at module import time

    def start(self, gui=False):
        sumo_binary = "sumo-gui" if gui else "sumo"
        traci.start([sumo_binary, "-c", self.sumo_cfg, "--step-length", str(self.step_length)])
        print("SUMO simulation started.")

    def get_queue_length(self, detector_id):
        return traci.lanearea.getLastStepVehicleNumber(detector_id)

    def get_current_phase(self):
        return traci.trafficlight.getPhase(self.TLS_ID)

    def get_state(self):
        # State: queue lengths + current phase
        q_vals = [self.get_queue_length(det) for det in self.detectors]
        phase = self.get_current_phase()
        return np.array(q_vals + [phase], dtype=np.float32)

    def apply_action(self, action):
        # Action 0: stay, Action 1: switch phase
        if action == 1:
            program = traci.trafficlight.getAllProgramLogics(self.TLS_ID)[0]
            num_phases = len(program.phases)
            next_phase = (self.get_current_phase() + 1) % num_phases
            traci.trafficlight.setPhase(self.TLS_ID, next_phase)

    def step(self, action):
        # Apply action
        self.apply_action(action)
        # Advance simulation by one step
        traci.simulationStep()
        # Get next state
        next_state = self.get_state()
        # Compute simple reward: negative total queue
        reward = -np.sum(next_state[:-1])
        # Done if no vehicles left
        done = traci.simulation.getMinExpectedNumber() == 0
        return next_state, reward, done

    def close(self):
        traci.close()
        print("SUMO simulation closed.")
