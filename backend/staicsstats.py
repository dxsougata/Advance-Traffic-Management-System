import os
import sys
import time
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

SUMO_CFG = "mlsumo.sumocfg"  # your SUMO config
TLS_ID = "J2"
DETECTORS = ["Node1-2-EB-0","Node1-2-EB-1","Node2-7-SB-0","Node2-7-SB-1",
             "Node2-3-EB-0","Node2-3-EB-1","Node2-5-NB-0","Node2-5-NB-1"]
LANES = ["Node1-2-EB_0","Node1-2-EB_1","Node2-7-SB_0","Node2-7-SB_1",
         "Node2-3-EB_0","Node2-3-EB_1","Node2-5-NB_0","Node2-5-NB_1"]
ACTION_SIZE = 4  # number of traffic light phases
ACTION_DURATION = 10  # steps per phase
TOTAL_STEPS = 500

# -----------------------------
# Load DQN model
# -----------------------------
MODEL_PATH = os.path.join(os.path.dirname(__file__), "trained_dqn_model.h5")
try:
    dqn_model = load_model(MODEL_PATH, compile=False)
    print(f"✅ Loaded DQN model: {MODEL_PATH}")
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    sys.exit(1)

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
    queues = [safe_get(traci.lanearea.getLastStepVehicleNumber,d) for d in DETECTORS]
    waits  = [safe_get(traci.lane.getWaitingTime,l) for l in LANES]
    halts  = [safe_get(traci.lanearea.getLastStepHaltingNumber,d) for d in DETECTORS]
    speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed,d) for d in DETECTORS]
    phase  = safe_get(traci.trafficlight.getPhase,TLS_ID)
    
    # normalize values (match training)
    queues = [min(q/20.0,1.0) for q in queues]
    waits  = [min(w/300.0,1.0) for w in waits]
    halts  = [min(h/15.0,1.0) for h in halts]
    speeds = [s/50.0 for s in speeds]
    phase_norm = phase/(ACTION_SIZE-1)
    return np.array(queues+waits+halts+speeds+[phase_norm],dtype=np.float32).reshape(1,-1)

def apply_dqn_action(action):
    current_phase = safe_get(traci.trafficlight.getPhase,TLS_ID)
    if current_phase != action:
        traci.trafficlight.setPhase(TLS_ID,action)

def run_simulation(dqn=True):
    traci.start(["sumo", "-c", SUMO_CFG, "--no-step-log", "--step-length","1"])
    step = 0
    action_counter = 0
    current_action = 0
    queue_history = []
    
    for step in range(TOTAL_STEPS):
        # choose action every ACTION_DURATION steps
        if dqn:
            if action_counter == 0:
                state = get_state()
                q_values = dqn_model.predict(state,verbose=0)[0]
                current_action = np.argmax(q_values)
                apply_dqn_action(current_action)
            action_counter = (action_counter + 1) % ACTION_DURATION
        else:
            # static signal: rotate phases every ACTION_DURATION steps
            if step % ACTION_DURATION == 0:
                phase = traci.trafficlight.getPhase(TLS_ID)
                traci.trafficlight.setPhase(TLS_ID,(phase+1)%ACTION_SIZE)
        
        traci.simulationStep()
        
        # collect total queue length
        queues = [safe_get(traci.lanearea.getLastStepVehicleNumber,d) for d in DETECTORS]
        queue_history.append(sum(queues))
    
    traci.close()
    return queue_history

# -----------------------------
# Run and compare
# -----------------------------
print("🚦 Running DQN simulation...")
dqn_queues = run_simulation(dqn=True)

print("🚦 Running Static simulation...")
static_queues = run_simulation(dqn=False)

# -----------------------------
# Plot results
# -----------------------------
plt.figure(figsize=(12,6))
plt.plot(dqn_queues,label="DQN Controlled",color='green')
plt.plot(static_queues,label="Static Signal",color='red')
plt.xlabel("Simulation Step")
plt.ylabel("Total Queue Length")
plt.title("DQN vs Static Traffic Signal Control")
plt.legend()
plt.grid(True)
plt.show()
