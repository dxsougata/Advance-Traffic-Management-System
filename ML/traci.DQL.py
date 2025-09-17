# ==============================
# Optimized DQN for Traffic Signal Control (SUMO + TraCI)
# Faster training without losing performance
# ==============================

import os
import sys
import random
import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import traci
from collections import deque

# ==============================
# SUMO Setup
# ==============================
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    sys.exit("Please declare environment variable 'SUMO_HOME'")

SUMO_CONFIG = ["sumo", "-c", "mlsumo.sumocfg", "--step-length", "1"]

# ==============================
# Simulation Parameters
# ==============================
EPISODES = 50
STEPS_PER_EP = 1500   # shorter episodes → faster training

# RL Hyperparameters
GAMMA = 0.9
EPSILON_START = 1.0
EPSILON_MIN = 0.05
EPSILON_DECAY = 0.995
LEARNING_RATE = 0.001
BATCH_SIZE = 128       # larger batch size
MEMORY_SIZE = 50000
TRAIN_EVERY = 20       # train every 20 steps (instead of 10)
TARGET_UPDATE = 100    # update target net every 100 steps

# Action Space
ACTIONS = [0, 1]   # 0 = keep, 1 = switch

# Detector IDs
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1"]
LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1"]

# Traffic Light ID
TLS_ID = "Node2"

# ==============================
# Replay Buffer
# ==============================
memory = deque(maxlen=MEMORY_SIZE)

# ==============================
# DQN Model
# ==============================
STATE_SIZE = 17
ACTION_SIZE = len(ACTIONS)

def build_model():
    model = keras.Sequential([
        layers.Input(shape=(STATE_SIZE,)),
        layers.Dense(64, activation='relu'),
        layers.Dense(64, activation='relu'),
        layers.Dense(ACTION_SIZE, activation='linear')
    ])
    model.compile(optimizer=keras.optimizers.Adam(learning_rate=LEARNING_RATE),
                  loss='mse')
    return model

policy_net = build_model()
target_net = build_model()
target_net.set_weights(policy_net.get_weights())  # sync weights initially

def to_array(state_tuple):
    return np.array(state_tuple, dtype=np.float32).reshape((1, -1))

# ==============================
# Safe SUMO Access
# ==============================
def safe_lane_vehicle_count(detector_id):
    try: return traci.lanearea.getLastStepVehicleNumber(detector_id)
    except traci.TraCIException: return 0

def safe_lane_waiting_time(lane_id):
    try: return traci.lane.getWaitingTime(lane_id)
    except traci.TraCIException: return 0

def safe_lane_halt_count(detector_id):
    try: return traci.lanearea.getLastStepHaltingNumber(detector_id)
    except traci.TraCIException: return 0

def safe_lane_speed(detector_id):
    try: return traci.lanearea.getLastStepMeanSpeed(detector_id)
    except traci.TraCIException: return 0

# ==============================
# State, Action, Reward
# ==============================
def get_state():
    queues = [safe_lane_vehicle_count(d) for d in DETECTORS]
    waits  = [safe_lane_waiting_time(l) for l in LANES]
    halts  = [safe_lane_halt_count(d) for d in DETECTORS]
    speeds = [safe_lane_speed(d) for d in DETECTORS]
    try: phase = traci.trafficlight.getPhase(TLS_ID)
    except traci.TraCIException: phase = 0
    return queues + waits + halts + speeds + [phase]

def apply_action(action):
    if action == 1:
        program = traci.trafficlight.getAllProgramLogics(TLS_ID)[0]
        num_phases = len(program.phases)
        next_phase = (traci.trafficlight.getPhase(TLS_ID) + 1) % num_phases
        traci.trafficlight.setPhase(TLS_ID, next_phase)

def get_reward(state, departed):
    queues = state[0:4]
    waits  = state[4:8]
    halts  = state[8:12]
    speeds = state[12:16]
    penalty = (sum(queues) + 0.5*sum(waits) + 2*sum(halts))
    reward = departed - penalty
    return reward

# ==============================
# Training Function
# ==============================
def train_model():
    if len(memory) < BATCH_SIZE * 5:  # wait until enough data
        return
    
    minibatch = random.sample(memory, BATCH_SIZE)
    states, targets = [], []

    for state, action, reward, next_state, done in minibatch:
        target = policy_net.predict(to_array(state), verbose=0)[0]
        if done:
            target[action] = reward
        else:
            Q_future = np.max(target_net.predict(to_array(next_state), verbose=0)[0])
            target[action] = reward + GAMMA * Q_future
        states.append(state)
        targets.append(target)

    # Faster than .fit()
    policy_net.train_on_batch(np.array(states), np.array(targets))

# ==============================
# Training Loop
# ==============================
step_history, reward_history, avg_queue_history = [], [], []
epsilon = EPSILON_START
step_count = 0

print("\n=== Starting Optimized Training ===")
for ep in range(EPISODES):
    traci.start(SUMO_CONFIG)
    state = get_state()
    cumulative_reward = 0
    total_queue = 0

    for step in range(STEPS_PER_EP):
        step_count += 1

        # Choose action
        if random.random() < epsilon:
            action = random.choice(ACTIONS)
        else:
            Q_vals = policy_net.predict(to_array(state), verbose=0)[0]
            action = int(np.argmax(Q_vals))

        apply_action(action)

        traci.simulationStep()
        departed = traci.simulation.getDepartedNumber()
        new_state = get_state()
        reward = get_reward(new_state, departed)
        cumulative_reward += reward
        total_queue += sum(new_state[0:4])

        # Store in memory
        memory.append((state, action, reward, new_state, False))
        state = new_state

        # Train model every N steps
        if step_count % TRAIN_EVERY == 0:
            train_model()

        # Update target net
        if step_count % TARGET_UPDATE == 0:
            target_net.set_weights(policy_net.get_weights())

        # Debug
        if step % 200 == 0:
            print(f"Ep {ep+1}/{EPISODES}, Step {step}, Reward {reward:.2f}, "
                  f"Epsilon {epsilon:.3f}, Queues {state[0:4]}, Phase {state[-1]}")

    # Decay epsilon
    if epsilon > EPSILON_MIN:
        epsilon *= EPSILON_DECAY

    traci.close()

    avg_queue = total_queue / STEPS_PER_EP
    step_history.append(ep+1)
    reward_history.append(cumulative_reward)
    avg_queue_history.append(avg_queue)

    # Save checkpoint
    policy_net.save(f"checkpoint_dqn_ep{ep+1}.h5")

    print(f"=== Episode {ep+1} finished: Reward={cumulative_reward:.2f}, Avg Queue={avg_queue:.2f} ===")

# Final save
policy_net.save("trained_dqn_model_final2.h5")
print("\nTraining finished. Model saved as trained_dqn_model_final2.h5")

# ==============================
# Visualization
# ==============================
plt.figure(figsize=(10,5))
plt.plot(step_history, reward_history, label="Cumulative Reward")
plt.xlabel("Episode"); plt.ylabel("Reward")
plt.title("DQN Training: Reward per Episode")
plt.legend(); plt.grid(True); plt.show()

plt.figure(figsize=(10,5))
plt.plot(step_history, avg_queue_history, label="Average Queue Length")
plt.xlabel("Episode"); plt.ylabel("Avg Queue")
plt.title("DQN Training: Average Queue per Episode")
plt.legend(); plt.grid(True); plt.show()
