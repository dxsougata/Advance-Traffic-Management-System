import os
import sys
import numpy as np

# SUMO imports
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    raise EnvironmentError("Please declare the environment variable 'SUMO_HOME'")

import traci

class SumoEnvironment:
    def __init__(self, sumo_cfg, step_length=1.0, gui=False):
        self.sumo_cfg = sumo_cfg
        self.step_length = step_length
        self.gui = gui
        self.sumo_binary = "sumo-gui" if gui else "sumo"

        self.TLS_ID = "J2"  # Traffic light ID
        self.detectors = [
            "Node1-2-EB-0", "Node1-2-EB-1",
            "Node2-7-SB-0", "Node2-7-SB-1",
            "Node2-3-EB-0", "Node2-3-EB-1",
            "Node2-5-NB-0", "Node2-5-NB-1"
        ]
        self.lanes = [
            "Node1-2-EB_0", "Node1-2-EB_1",
            "Node2-7-SB_0", "Node2-7-SB_1",
            "Node2-3-EB_0", "Node2-3-EB_1",
            "Node2-5-NB_0", "Node2-5-NB_1"
        ]

        self.state_size = len(self.detectors)*4 + 1
        self.action_size = 4
        self.simulation_running = False
        self.step_counter = 0

    def start(self, gui=None):
        if gui is not None:
            self.gui = gui
            self.sumo_binary = "sumo-gui" if gui else "sumo"

        if not self.simulation_running:
            try:
                sumo_cmd = [
                    self.sumo_binary,
                    "-c", self.sumo_cfg,
                    "--no-step-log", "true",
                    "--time-to-teleport", "-1",
                    "--step-length", str(self.step_length),
                    "--start"
                ]
                traci.start(sumo_cmd)
                self.simulation_running = True
                self.step_counter = 0
                print(f"✅ SUMO started with config: {self.sumo_cfg}")
            except Exception as e:
                print(f"❌ Failed to start SUMO: {e}")
                raise

    def close(self):
        if self.simulation_running:
            try:
                traci.close()
                self.simulation_running = False
                print("🛑 SUMO simulation closed")
            except Exception as e:
                print(f"❌ Error closing SUMO: {e}")

    def safe_get(self, func, *args, default=0):
        try:
            result = func(*args)
            return result if result is not None else default
        except traci.TraCIException:
            return default

    def get_state(self):
        if not self.simulation_running:
            return np.zeros(self.state_size)

        queues = [self.safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in self.detectors]
        waits = [self.safe_get(traci.lane.getWaitingTime, l) for l in self.lanes]
        halts = [self.safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in self.detectors]
        speeds = [self.safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in self.detectors]

        try:
            phase = traci.trafficlight.getPhase(self.TLS_ID)
        except traci.TraCIException:
            phase = 0

        # Normalization
        queues_norm = [min(q/20.0, 1.0) for q in queues]
        waits_norm = [min(w/300.0, 1.0) for w in waits]
        halts_norm = [min(h/15.0, 1.0) for h in halts]
        speeds_norm = [s/50.0 for s in speeds]
        phase_norm = phase / (self.action_size - 1)

        state = np.array(queues_norm + waits_norm + halts_norm + speeds_norm + [phase_norm], dtype=np.float32)
        return state

    def apply_action(self, action):
        if not self.simulation_running:
            return
        try:
            current_phase = traci.trafficlight.getPhase(self.TLS_ID)
            if current_phase != action:
                traci.trafficlight.setPhase(self.TLS_ID, action)
        except traci.TraCIException as e:
            print(f"❌ Error applying action {action}: {e}")

    def calculate_reward(self):
        if not self.simulation_running:
            return 0
        queues = [self.safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in self.detectors]
        halts = [self.safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in self.detectors]
        waits = [self.safe_get(traci.lane.getWaitingTime, l) for l in self.lanes]
        arrived = self.safe_get(traci.simulation.getArrivedNumber)
        reward = arrived*10 - sum(queues)*5 - sum(waits)*0.01 - sum(halts)*8
        return reward

    def step(self, action):
        if not self.simulation_running:
            return np.zeros(self.state_size), 0, True
        try:
            self.apply_action(action)
            traci.simulationStep()
            self.step_counter += 1
            next_state = self.get_state()
            reward = self.calculate_reward()
            done = (self.safe_get(traci.simulation.getMinExpectedNumber) == 0)
            return next_state, reward, done
        except traci.TraCIException as e:
            print(f"❌ Simulation step error: {e}")
            self.close()
            return np.zeros(self.state_size), -50, True
