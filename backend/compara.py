import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import traci
from tensorflow.keras.models import load_model

# -----------------------------
# SUMO Setup
# -----------------------------
if "SUMO_HOME" not in os.environ:
    raise SystemExit("Please declare environment variable 'SUMO_HOME'")

tools_path = os.path.join(os.environ["SUMO_HOME"], "tools")
if tools_path not in sys.path:
    sys.path.append(tools_path)

SUMO_CFG = "mlsumo.sumocfg"
TLS_ID = "J2"
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-EB-0", "Node2-3-EB-1", "Node2-5-NB-0", "Node2-5-NB-1"]

LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-EB_0", "Node2-3-EB_1", "Node2-5-NB_0", "Node2-5-NB_1"]
ACTION_SIZE = 4  
ACTION_DURATION = 10 
TOTAL_STEPS = 2000

# -----------------------------
# Load DQN model 
# -----------------------------
MODEL_PATH = os.path.join(os.path.dirname(__file__), "trained_dqn_model.h5")
try:
    dqn_model = load_model(MODEL_PATH, compile=False)
    print(f"✅ Loaded DQN model: {MODEL_PATH}")
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    dqn_model = None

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
    speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS]
    phase  = safe_get(traci.trafficlight.getPhase, TLS_ID)

    # Normalize values (match training)
    queues = [min(q / 20.0, 1.0) for q in queues]
    waits  = [min(w / 300.0, 1.0) for w in waits]
    halts  = [min(h / 15.0, 1.0) for h in halts]
    speeds = [s / 50.0 for s in speeds]
    phase_norm = phase / (ACTION_SIZE - 1)
    return np.array(queues + waits + halts + speeds + [phase_norm], dtype=np.float32).reshape(1, -1)

def run_simulation(dqn_mode=True):
    """
    Runs a SUMO simulation and returns queue data.
    """
    traci_args = [
        "sumo",
        "-c", SUMO_CFG,
        "--no-step-log", "true",
        "--step-length", "1",
        "--start",
        "--no-warnings" 
    ]
    traci.start(traci_args)

    queue_history = []
    
    # Static control variables for non-DQN mode
    static_green_duration = 30
    static_yellow_duration = 3
    static_phase_timer = 0
    current_static_phase = 0

    try:
        step = 0
        while step < TOTAL_STEPS:
            traci.simulationStep()
            step += 1
            
            # Static control logic
            if not dqn_mode:
                static_phase_timer += 1
                if current_static_phase in [0, 2]:  # Green phase
                    if static_phase_timer >= static_green_duration:
                        current_static_phase += 1
                        static_phase_timer = 0
                elif current_static_phase in [1, 3]:  # Yellow phase
                    if static_phase_timer >= static_yellow_duration:
                        current_static_phase = (current_static_phase + 1) % ACTION_SIZE
                        static_phase_timer = 0
                traci.trafficlight.setPhase(TLS_ID, current_static_phase)
            
            # DQN control logic
            elif dqn_model:
                if step % ACTION_DURATION == 0:
                    state = get_state()
                    q_values = dqn_model.predict(state, verbose=0)[0]
                    action = np.argmax(q_values)
                    current_phase = safe_get(traci.trafficlight.getPhase, TLS_ID)
                    if current_phase != action:
                        traci.trafficlight.setPhase(TLS_ID, action)

            # Collect total queue length (number of halting vehicles)
            queues = [safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in DETECTORS]
            queue_history.append(sum(queues))
    
    finally:
        traci.close()
        
    return queue_history

# -----------------------------
# Run and Plot Comparison
# -----------------------------
# -----------------------------
# Run and Plot Comparison
# -----------------------------
if __name__ == "__main__":
    print("🚦 Running DQN simulation...")
    dqn_queues = run_simulation(dqn_mode=True)

    print("🚦 Running Static simulation...")
    static_queues = run_simulation(dqn_mode=False)

    # Calculate the average queue length for each simulation
    dqn_avg_queue = np.mean(dqn_queues) if dqn_queues else 0
    static_avg_queue = np.mean(static_queues) if static_queues else 0

    # Data for the bar chart
    labels = ['DQN Model', 'Static Controller']
    average_queues = [dqn_avg_queue, static_avg_queue]

    # Create the bar chart
    plt.figure(figsize=(8, 6))
    plt.bar(labels, average_queues, color=['green', 'red'])
    plt.ylabel("Average Queue Length (Halts)", fontsize=12)
    plt.title("Average Queue Length Comparison", fontsize=14)
    plt.grid(axis='y', linestyle='--', alpha=0.6)
    plt.tight_layout()
    plt.show()

    # Display summary statistics in terminal
    print("\n--- Summary Statistics ---")
    print(f"DQN Model Average Queue Length: {dqn_avg_queue:.2f} vehicles")
    print(f"Static Controller Average Queue Length: {static_avg_queue:.2f} vehicles")
    print("---" * 8)