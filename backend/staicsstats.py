import os
import sys
import time
import numpy as np
import traci

# -----------------------------
# SUMO Setup
# -----------------------------
if "SUMO_HOME" not in os.environ:
    raise SystemExit("Please declare environment variable 'SUMO_HOME'")

tools_path = os.path.join(os.environ["SUMO_HOME"], "tools")
if tools_path not in sys.path:
    sys.path.append(tools_path)

SUMO_CFG = "mlsumo.sumocfg"
ACTION_DURATION = 15    # Fixed duration per phase
SLEEP_SECONDS = 0.1     # For GUI visualization

# -----------------------------
# SUMO Detector and Traffic Light IDs
# -----------------------------
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-EB-0", "Node2-3-EB-1", "Node2-5-NB-0", "Node2-5-NB-1"]

LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-EB_0", "Node2-3-EB_1", "Node2-5-NB_0", "Node2-5-NB_1"]

TLS_ID = "J2"
ACTION_SIZE = 4  # 4 fixed phases

# -----------------------------
# Helper Functions
# -----------------------------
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

    phase = safe_get(traci.trafficlight.getPhase, TLS_ID, default=0)

    return {
        "queues": queues,
        "waits": waits,
        "halts": halts,
        "phase": phase
    }

def get_reward():
    try:
        total_waiting = sum([safe_get(traci.lane.getWaitingTime, lane) for lane in LANES])
        total_vehicles = sum([safe_get(traci.lanearea.getLastStepVehicleNumber, det) for det in DETECTORS])
        halting_vehicles = sum([safe_get(traci.lanearea.getLastStepHaltingNumber, det) for det in DETECTORS])
        arrived_last_step = traci.simulation.getArrivedNumber() 

        throughput_reward = arrived_last_step * 20
        queue_penalty = total_vehicles * 1.0
        wait_penalty = total_waiting * 0.1
        halt_penalty = halting_vehicles * 5.0
        flow_bonus = max(0, 50 - total_vehicles) * 0.5

        return throughput_reward + flow_bonus - queue_penalty - wait_penalty - halt_penalty
    except:
        return -10

# -----------------------------
# Evaluation Metrics
# -----------------------------
class TrafficMetrics:
    def __init__(self):
        self.queue_lengths = []
        self.phase_changes = 0
        self.rewards = []
        self.last_phase = None
        self.vehicles_arrived = 0
        self.vehicles_departed = 0
        self.step_count = 0

    def update(self, step, current_phase, state, reward):
        self.step_count = step
        self.rewards.append(reward)

        if self.last_phase is not None and self.last_phase != current_phase:
            self.phase_changes += 1
        self.last_phase = current_phase

        self.queue_lengths.append(sum(state["queues"]))
        self.vehicles_arrived += traci.simulation.getArrivedNumber()
        self.vehicles_departed += traci.simulation.getDepartedNumber()

    def get_summary(self):
        avg_queue = np.mean(self.queue_lengths) if self.queue_lengths else 0
        avg_reward = np.mean(self.rewards) if self.rewards else 0
        total_reward = sum(self.rewards)
        return {
            "avg_queue_length": avg_queue,
            "avg_reward_per_step": avg_reward,
            "total_reward": total_reward,
            "phase_changes": self.phase_changes,
            "vehicles_arrived": self.vehicles_arrived,
            "vehicles_departed": self.vehicles_departed,
            "steps_completed": self.step_count
        }

# -----------------------------
# Run Simulation
# -----------------------------
TOTAL_STEPS = 300
metrics = TrafficMetrics()

print("🚦 Starting STATIC TRAFFIC CONTROL Evaluation...")

traci.start(["sumo-gui", "-c", SUMO_CFG, "--step-length", "1", "--no-step-log"])

try:
    current_action = 0
    action_counter = 0

    for step in range(TOTAL_STEPS):
        if traci.simulation.getMinExpectedNumber() == 0:
            print(f"🏁 No more vehicles at step {step}. Ending evaluation.")
            break

        # Change traffic light phase every ACTION_DURATION steps
        if action_counter == 0:
            traci.trafficlight.setPhase(TLS_ID, current_action)
            current_action = (current_action + 1) % ACTION_SIZE

        traci.simulationStep()

        state = get_state()
        reward = get_reward()

        metrics.update(step, state["phase"], state, reward)

        action_counter = (action_counter + 1) % ACTION_DURATION

        if step % 50 == 0:
            print(f"📈 Step {step}: Phase={state['phase']}, Queue={sum(state['queues'])}, Reward={reward:.2f}")

        if SLEEP_SECONDS > 0:
            time.sleep(SLEEP_SECONDS)

finally:
    traci.close()
    print("✅ Simulation finished and SUMO closed.")

# -----------------------------
# Print Evaluation Report
# -----------------------------
print("\n" + "="*70)
print("📊 STATIC TRAFFIC CONTROL PERFORMANCE")
print("="*70)

summary = metrics.get_summary()

print(f"🚗 Average Queue Length: {summary['avg_queue_length']:.2f} vehicles")
print(f"🔄 Total Phase Changes: {summary['phase_changes']}")
print(f"🚦 Steps Completed: {summary['steps_completed']}")
print(f"✅ Vehicles Arrived: {summary['vehicles_arrived']}")
print(f"🚀 Vehicles Departed: {summary['vehicles_departed']}")
