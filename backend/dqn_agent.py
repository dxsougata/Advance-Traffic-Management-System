import os
import sys
import numpy as np
import random
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import traci
from collections import deque
import matplotlib.pyplot as plt

# ==============================
# SUMO Setup
# ==============================
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    raise EnvironmentError("Please declare the environment variable 'SUMO_HOME'")

SUMO_BINARY = "sumo"  # or "sumo-gui"
SUMO_CONFIG = "mlsumo.sumocfg"  # your SUMO config

# ==============================
# Traffic Light & Detectors
# ==============================
TLS_ID = "Node2"
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-WB-0", "Node2-3-WB-1", "Node2-5-NB-0", "Node2-5-NB-1"]

LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-WB_0", "Node2-3-WB_1", "Node2-5-NB_0", "Node2-5-NB_1"]

STATE_SIZE = len(DETECTORS)*4 + 1  # queues, waits, halts, speeds + current phase
ACTION_SIZE = 4  # assume 4 traffic light phases

# Action duration (how long to maintain each phase)
ACTION_DURATION = 10  # seconds

# ==============================
# DQN Parameters
# ==============================
GAMMA = 0.95
LR = 0.001
EPSILON = 1.0
EPSILON_MIN = 0.05
EPSILON_DECAY = 0.995
BATCH_SIZE = 64
MEMORY = deque(maxlen=50000)

# Update target network frequency
TARGET_UPDATE_FREQ = 10

# ==============================
# Build DQN Model
# ==============================
def build_model():
    model = keras.Sequential([
        layers.Input(shape=(STATE_SIZE,)),
        layers.Dense(128, activation='relu'),
        layers.Dense(128, activation='relu'),
        layers.Dense(64, activation='relu'),
        layers.Dense(ACTION_SIZE, activation='linear')
    ])
    model.compile(optimizer=keras.optimizers.Adam(learning_rate=LR), loss='mse')
    return model

model = build_model()
target_model = build_model()
target_model.set_weights(model.get_weights())

# ==============================
# SUMO Safe Access
# ==============================
def safe_get(func, *args, default=0):
    try:
        result = func(*args)
        return result if result is not None else default
    except traci.TraCIException:
        return default

def get_state():
    """Get normalized state vector"""
    queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
    waits  = [safe_get(traci.lane.getWaitingTime, l) for l in LANES]
    halts  = [safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in DETECTORS]
    speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS]
    
    try:
        phase = traci.trafficlight.getPhase(TLS_ID)
    except traci.TraCIException:
        phase = 0
    
    # Normalize values
    queues = [min(q/20.0, 1.0) for q in queues]  # Cap at 20 vehicles
    waits = [min(w/300.0, 1.0) for w in waits]   # Cap at 300 seconds
    halts = [min(h/15.0, 1.0) for h in halts]    # Cap at 15 vehicles
    speeds = [s/50.0 for s in speeds]            # Normalize by max speed (50 km/h)
    phase_norm = phase / (ACTION_SIZE - 1)        # Normalize phase
    
    return np.array(queues + waits + halts + speeds + [phase_norm], dtype=np.float32)

def apply_action(action):
    """Apply action and maintain it for ACTION_DURATION steps"""
    try:
        current_phase = traci.trafficlight.getPhase(TLS_ID)
        if current_phase != action:
            traci.trafficlight.setPhase(TLS_ID, action)
    except traci.TraCIException:
        pass

def get_reward():
    """Calculate reward based on traffic efficiency metrics"""
    try:
        # Get traffic metrics
        total_vehicles = traci.simulation.getMinExpectedNumber()
        departed = traci.simulation.getDepartedNumber()
        arrived = traci.simulation.getArrivedNumber()
        
        # Get current state for queue and wait info
        state = get_state()
        queues = state[0:8]  # Already normalized
        waits = state[8:16]  # Already normalized
        halts = state[16:24] # Already normalized
        
        # Reward components
        throughput_reward = arrived * 10  # Reward for vehicles completing trips
        queue_penalty = sum(queues) * 5   # Penalty for long queues
        wait_penalty = sum(waits) * 3     # Penalty for waiting time
        halt_penalty = sum(halts) * 8     # Heavy penalty for stopped vehicles
        
        reward = throughput_reward - queue_penalty - wait_penalty - halt_penalty
        
        return reward
        
    except traci.TraCIException:
        return -10  # Penalty for simulation errors

# ==============================
# Experience Replay with Double DQN
# ==============================
def replay():
    if len(MEMORY) < BATCH_SIZE:
        return
        
    minibatch = random.sample(MEMORY, BATCH_SIZE)
    states = np.array([transition[0] for transition in minibatch])
    actions = np.array([transition[1] for transition in minibatch])
    rewards = np.array([transition[2] for transition in minibatch])
    next_states = np.array([transition[3] for transition in minibatch])
    dones = np.array([transition[4] for transition in minibatch])
    
    # Double DQN: use main network to select actions, target network to evaluate
    current_q = model.predict(states, verbose=0)
    next_q_main = model.predict(next_states, verbose=0)
    next_q_target = target_model.predict(next_states, verbose=0)
    
    targets = current_q.copy()
    
    for i in range(BATCH_SIZE):
        if dones[i]:
            targets[i][actions[i]] = rewards[i]
        else:
            # Double DQN update
            best_action = np.argmax(next_q_main[i])
            targets[i][actions[i]] = rewards[i] + GAMMA * next_q_target[i][best_action]
    
    model.fit(states, targets, epochs=1, verbose=0)

# ==============================
# Training Loop
# ==============================
EPISODES = 500
STEPS_PER_EPISODE = 1000
moving_avg_rewards = []
episode_rewards = []

for episode in range(EPISODES):
    print(f"\n🚦 Starting Episode {episode+1}/{EPISODES}")
    
    # Start SUMO simulation
    traci.start([SUMO_BINARY, "-c", SUMO_CONFIG, "--no-step-log", "true", 
                "--time-to-teleport", "-1", "--step-length", "1"])
    
    state = get_state()
    total_reward = 0
    action_counter = 0  # Track steps since last action
    current_action = 0
    
    for step in range(STEPS_PER_EPISODE):
        # Check if simulation should continue
        if traci.simulation.getMinExpectedNumber() == 0:
            print(f"[Ep {episode+1}] No vehicles left at step {step}. Ending episode early.")
            break
        
        # Take action every ACTION_DURATION steps
        if action_counter == 0:
            # Choose action using ε-greedy policy
            if np.random.rand() <= EPSILON:
                current_action = np.random.randint(ACTION_SIZE)
            else:
                q_values = model.predict(np.array([state]), verbose=0)
                current_action = np.argmax(q_values[0])
            
            apply_action(current_action)
            action_state = state.copy()  # Store state when action was taken
        
        # Advance simulation
        traci.simulationStep()
        next_state = get_state()
        reward = get_reward()
        total_reward += reward
        
        action_counter += 1
        
        # Store experience when action duration is complete
        if action_counter >= ACTION_DURATION:
            done = (step >= STEPS_PER_EPISODE - ACTION_DURATION)
            MEMORY.append((action_state, current_action, reward, next_state, done))
            action_counter = 0
            
            # Train the model
            replay()
        
        state = next_state
        
        # Debug logs every 100 steps
        if step % 100 == 0:
            queues_raw = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
            vehicles_remaining = traci.simulation.getMinExpectedNumber()
            print(f"[Ep {episode+1}, Step {step}] Reward={total_reward:.2f}, "
                  f"Queues={sum(queues_raw)}, Vehicles={vehicles_remaining}, "
                  f"Action={current_action}")
    
    traci.close()
    
    # Decay epsilon
    if EPSILON > EPSILON_MIN:
        EPSILON *= EPSILON_DECAY
    
    # Track rewards
    episode_rewards.append(total_reward)
    
    # Calculate moving average
    if len(moving_avg_rewards) == 0:
        moving_avg_rewards.append(total_reward)
    else:
        moving_avg_rewards.append(0.9 * moving_avg_rewards[-1] + 0.1 * total_reward)
    
    print(f"✅ Episode {episode+1} finished. Total Reward={total_reward:.2f}, "
          f"Epsilon={EPSILON:.3f}, MovingAvg={moving_avg_rewards[-1]:.2f}")
    
    # Update target network
    if episode % TARGET_UPDATE_FREQ == 0:
        target_model.set_weights(model.get_weights())
        print(f"🔄 Target network updated")
    
    # Save checkpoint
    if (episode + 1) % 50 == 0:
        checkpoint_path = f"dqn_checkpoint_ep{episode+1}.h5"
        model.save(checkpoint_path)
        print(f"💾 Checkpoint saved: {checkpoint_path}")

# ==============================
# Save final model
# ==============================
model.save("trained_dqn_model.h5")
print("🎯 Training complete. Model saved as trained_dqn_model.h5")

# ==============================
# Plot results
# ==============================
plt.figure(figsize=(12, 4))

plt.subplot(1, 2, 1)
plt.plot(episode_rewards, alpha=0.6, label="Episode Reward")
plt.plot(moving_avg_rewards, label="Moving Avg Reward", linewidth=2)
plt.xlabel("Episode")
plt.ylabel("Reward")
plt.title("Training Progress")
plt.legend()

plt.subplot(1, 2, 2)
epsilon_values = [EPSILON_MIN + (1.0 - EPSILON_MIN) * (EPSILON_DECAY ** i) for i in range(EPISODES)]
plt.plot(epsilon_values)
plt.xlabel("Episode")
plt.ylabel("Epsilon")
plt.title("Exploration Rate Decay")

plt.tight_layout()
plt.show()

print("\n📊 Training Statistics:")
print(f"Final Average Reward: {np.mean(episode_rewards[-50:]):.2f}")
print(f"Best Episode Reward: {max(episode_rewards):.2f}")
print(f"Final Epsilon: {EPSILON:.3f}")