import os
import sys
import numpy as np
from tensorflow.keras.models import load_model
import matplotlib.pyplot as plt

# ======================
# Paths & Model Loading
# ======================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "trained_dqn_model.h5")

if not os.path.exists(MODEL_PATH):
    sys.exit(
        f"Model file not found at '{MODEL_PATH}'. Ensure the file exists next to 'eval.py' or update MODEL_PATH."
    )

dqn_model = load_model(MODEL_PATH, compile=False)  # compile=False avoids mse deserialization error
print(f"Loaded trained DQN model from {MODEL_PATH}")

# ======================
# SUMO Setup
# ======================
if "SUMO_HOME" in os.environ:
    tools = os.path.join(os.environ["SUMO_HOME"], "tools")
    sys.path.append(tools)
else:
    sys.exit("Please declare environment variable 'SUMO_HOME'")

import traci

SUMO_CFG = os.path.join(BASE_DIR, "mlsumo.sumocfg")
TOTAL_TEST_STEPS = 2000

# Detector IDs
detectors = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1"]
TLS_ID = "Node2"

# ======================
# Helper Functions
# ======================
def to_array(state_tuple):
    return np.array(state_tuple, dtype=np.float32).reshape((1, -1))

def get_queue_length(detector_id):
    return traci.lanearea.getLastStepVehicleNumber(detector_id)

def get_current_phase(tls_id):
    return traci.trafficlight.getPhase(tls_id)

def get_state():
    q_vals = [get_queue_length(det) for det in detectors]
    current_phase = get_current_phase(TLS_ID)
    return tuple(q_vals + [current_phase])

def apply_action(action):
    if action == 1:  # Switch phase
        program = traci.trafficlight.getAllProgramLogics(TLS_ID)[0]
        num_phases = len(program.phases)
        next_phase = (get_current_phase(TLS_ID) + 1) % num_phases
        traci.trafficlight.setPhase(TLS_ID, next_phase)

# ======================
# Run Simulation Function
# ======================
def run_simulation(control_type="dqn"):
    sumo_cmd = ["sumo", "-c", SUMO_CFG, "--step-length", "1"]
    traci.start(sumo_cmd)

    total_queue_history = []
    step_queue_data = []

    for step in range(TOTAL_TEST_STEPS):
        state = get_state()
        if control_type == "dqn":
            # Choose action greedily (no epsilon)
            Q_values = dqn_model.predict(to_array(state), verbose=0)[0]
            action = int(np.argmax(Q_values))
            apply_action(action)
        # If "static", no action is applied (traffic lights remain static)

        traci.simulationStep()
        total_queue = sum(state[:-1])
        total_queue_history.append(total_queue)
        step_queue_data.append(state[:-1])

    traci.close()
    step_queue_data = np.array(step_queue_data)
    avg_queue_per_detector = np.mean(step_queue_data, axis=0)
    return total_queue_history, avg_queue_per_detector

# ======================
# Run DQN Simulation
# ======================
dqn_queue_history, dqn_avg_queue = run_simulation(control_type="dqn")
print("\n=== DQN Traffic Light Control Average Queues ===")
for i, det in enumerate(detectors):
    print(f"{det}: {dqn_avg_queue[i]:.2f} vehicles")

# ======================
# Run Static Simulation
# ======================
static_queue_history, static_avg_queue = run_simulation(control_type="static")
print("\n=== Static Traffic Light Average Queues ===")
for i, det in enumerate(detectors):
    print(f"{det}: {static_avg_queue[i]:.2f} vehicles")

# ======================
# Visualization: Compare Total Queue
# ======================
plt.figure(figsize=(12, 6))
plt.plot(range(TOTAL_TEST_STEPS), dqn_queue_history, label="DQN Controlled", alpha=0.8)
plt.plot(range(TOTAL_TEST_STEPS), static_queue_history, label="Static Traffic Light", alpha=0.8)
plt.xlabel("Simulation Step")
plt.ylabel("Total Queue Length")
plt.title("Comparison: DQN vs Static Traffic Light Control")
plt.legend()
plt.grid(True)
plt.show()

# ======================
# Bar Plot: Average Queue per Detector
# ======================
x = np.arange(len(detectors))
width = 0.35

plt.figure(figsize=(10, 6))
plt.bar(x - width/2, dqn_avg_queue, width, label="DQN Controlled")
plt.bar(x + width/2, static_avg_queue, width, label="Static")
plt.xticks(x, detectors)
plt.ylabel("Average Queue Length")
plt.title("Average Queue per Detector: DQN vs Static")
plt.legend()
plt.grid(True)
plt.show()
