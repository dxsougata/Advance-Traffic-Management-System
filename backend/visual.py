import os
import sys
import time
import numpy as np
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

# SUMO configuration file
SUMO_CFG = "mlsumo.sumocfg"
MIN_PHASE_DURATION = 5      # Minimum steps to hold a phase before switching
ACTION_DURATION = 15        # Steps to maintain each action (match training)
SLEEP_SECONDS = 0.1         # For GUI visualization

# -----------------------------
# Load Trained DQN Model
# -----------------------------
MODEL_PATH = "trained_dqn_model.h5"
try:
    model = load_model(MODEL_PATH, compile=False)
    print(f"✅ Loaded trained model: {MODEL_PATH}")
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    sys.exit(1)

# -----------------------------
# SUMO Detector and Traffic Light IDs (MATCH TRAINING)
# -----------------------------
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-EB-0", "Node2-3-EB-1", "Node2-5-NB-0", "Node2-5-NB-1"]

LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-EB_0", "Node2-3-EB_1", "Node2-5-NB_0", "Node2-5-NB_1"]

TLS_ID = "J2"

ACTION_SIZE = 4  # Must match training (4 phases)
STATE_SIZE = len(DETECTORS)*4 + 1  # Must match training

# -----------------------------
# Helper Functions (MATCH TRAINING EXACTLY)
# -----------------------------
def safe_get(func, *args, default=0):
    """Safe wrapper for TraCI calls - matches training code"""
    try:
        result = func(*args)
        return result if result is not None else default
    except traci.TraCIException:
        return default

def get_state():
    """Get normalized state vector - MUST MATCH TRAINING"""
    queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
    waits  = [safe_get(traci.lane.getWaitingTime, l) for l in LANES]
    halts  = [safe_get(traci.lanearea.getLastStepHaltingNumber, d) for d in DETECTORS]
    speeds = [safe_get(traci.lanearea.getLastStepMeanSpeed, d) for d in DETECTORS]
    
    try:
        phase = traci.trafficlight.getPhase(TLS_ID)
    except traci.TraCIException:
        phase = 0
    
    # Normalize values - MUST MATCH TRAINING EXACTLY
    queues = [min(q/20.0, 1.0) for q in queues]  # Cap at 20 vehicles
    waits = [min(w/300.0, 1.0) for w in waits]   # Cap at 300 seconds
    halts = [min(h/15.0, 1.0) for h in halts]    # Cap at 15 vehicles
    speeds = [s/50.0 for s in speeds]            # Normalize by max speed (50 km/h)
    phase_norm = phase / (ACTION_SIZE - 1)        # Normalize phase
    
    state = np.array(queues + waits + halts + speeds + [phase_norm], dtype=np.float32)
    return state.reshape(1, -1)  # Add batch dimension for model

def apply_action(action, last_action_time, current_time):
    """Apply action with minimum phase duration - matches training"""
    try:
        current_phase = traci.trafficlight.getPhase(TLS_ID)
        
        # Only change phase if minimum duration has passed or it's a different action
        if current_phase != action and (current_time - last_action_time) >= MIN_PHASE_DURATION:
            traci.trafficlight.setPhase(TLS_ID, action)
            print(f"🔄 Switching from phase {current_phase} to phase {action}")
            return current_time  # Return new action time
        
        return last_action_time  # Return unchanged action time
        
    except traci.TraCIException as e:
        print(f"⚠️ Failed to set phase: {e}")
        return last_action_time

def get_reward():
    """Calculate reward - matches training (for evaluation purposes)"""
    try:
        # Get raw traffic metrics
        total_waiting = sum([safe_get(traci.lane.getWaitingTime, lane) for lane in LANES])
        total_vehicles = sum([safe_get(traci.lanearea.getLastStepVehicleNumber, det) for det in DETECTORS])
        halting_vehicles = sum([safe_get(traci.lanearea.getLastStepHaltingNumber, det) for det in DETECTORS])
        
        # Get throughput metrics
        arrived_last_step = traci.simulation.getArrivedNumber() 
        
        # Calculate reward components (matches training)
        throughput_reward = arrived_last_step * 20
        queue_penalty = total_vehicles * 1.0
        wait_penalty = total_waiting * 0.1
        halt_penalty = halting_vehicles * 5.0
        flow_bonus = max(0, 50 - total_vehicles) * 0.5
        
        reward = throughput_reward + flow_bonus - queue_penalty - wait_penalty - halt_penalty
        return reward
        
    except traci.TraCIException:
        return -10

# -----------------------------
# Evaluation Metrics
# -----------------------------
class TrafficMetrics:
    def __init__(self):
        self.total_waiting_time = 0
        self.total_vehicles_processed = 0
        self.queue_lengths = []
        self.phase_changes = 0
        self.rewards = []
        self.step_count = 0
        self.last_phase = None
        self.vehicles_arrived = 0
        self.vehicles_departed = 0
        
    def update(self, step, current_phase, state, reward):
        self.step_count = step
        self.rewards.append(reward)
        
        # Count phase changes
        if self.last_phase is not None and self.last_phase != current_phase:
            self.phase_changes += 1
        self.last_phase = current_phase
        
        # Extract queue info from normalized state
        raw_queues = [int(q * 20) for q in state[0][0:8]]  # Denormalize queues
        self.queue_lengths.append(sum(raw_queues))
        
        # Track vehicles
        try:
            self.vehicles_arrived += traci.simulation.getArrivedNumber()
            self.vehicles_departed += traci.simulation.getDepartedNumber()
        except:
            pass
    
    def get_summary(self):
        avg_queue = np.mean(self.queue_lengths) if self.queue_lengths else 0
        avg_reward = np.mean(self.rewards) if self.rewards else 0
        total_reward = sum(self.rewards)
        
        return {
            'avg_queue_length': avg_queue,
            'avg_reward_per_step': avg_reward,
            'total_reward': total_reward,
            'total_phase_changes': self.phase_changes,
            'vehicles_arrived': self.vehicles_arrived,
            'vehicles_departed': self.vehicles_departed,
            'steps_completed': self.step_count,
            'efficiency_score': self.calculate_efficiency_score()
        }
    
    def calculate_efficiency_score(self):
        """Calculate efficiency score based on multiple metrics"""
        if not self.rewards or not self.queue_lengths:
            return 0
            
        # Normalize metrics (0-100 scale)
        avg_reward = np.mean(self.rewards)
        avg_queue = np.mean(self.queue_lengths)
        
        # Reward score (higher rewards = better)
        reward_score = min(100, max(0, (avg_reward + 50) * 2))  # Scale around 0
        
        # Queue score (lower queues = better)
        queue_score = max(0, 100 - avg_queue * 5)
        
        # Throughput score
        throughput_rate = self.vehicles_arrived / max(1, self.step_count) * 100
        throughput_score = min(100, throughput_rate * 50)
        
        return (reward_score + queue_score + throughput_score) / 3

# -----------------------------
# Run Simulation
# -----------------------------
TOTAL_STEPS = 1000
metrics = TrafficMetrics()

print("🚦 Starting DQN Model Evaluation...")
print(f"📊 Expected state size: {STATE_SIZE}")

# Start SUMO
traci.start(["sumo-gui", "-c", SUMO_CFG, "--step-length", "1", "--no-step-log"])

try:
    # Verify state size matches model
    initial_state = get_state()
    print(f"✅ Actual state size: {initial_state.shape[1]}")
    
    if initial_state.shape[1] != STATE_SIZE:
        print(f"❌ ERROR: State size mismatch! Expected {STATE_SIZE}, got {initial_state.shape[1]}")
        sys.exit(1)
    
    state = initial_state
    last_action_time = 0
    action_counter = 0
    current_action = 0
    total_reward = 0
    
    print("🎯 Starting evaluation loop...")
    
    for step in range(TOTAL_STEPS):
        # Check if simulation should continue
        if traci.simulation.getMinExpectedNumber() == 0:
            print(f"🏁 No more vehicles at step {step}. Ending evaluation.")
            break
        
        # Take action every ACTION_DURATION steps (matches training)
        if action_counter == 0:
            # Use trained model to choose action (no exploration)
            q_values = model.predict(state, verbose=0)[0]
            current_action = np.argmax(q_values)
            
            # Apply action
            last_action_time = apply_action(current_action, last_action_time, step)
            
            # Debug output
            if step % 100 == 0:
                print(f"🧠 Step {step}: Q-values={q_values}, Chosen action={current_action}")
        
        # Advance simulation
        traci.simulationStep()
        
        # Get new state and reward
        next_state = get_state()
        reward = get_reward()
        total_reward += reward
        
        # Update metrics
        current_phase = safe_get(traci.trafficlight.getPhase, TLS_ID)
        metrics.update(step, current_phase, state, reward)
        
        # Update for next iteration
        state = next_state
        action_counter = (action_counter + 1) % ACTION_DURATION
        
        # Progress logging
        if step % 50 == 0:
            raw_queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
            vehicles_remaining = traci.simulation.getMinExpectedNumber()
            print(f"📈 Step {step}: Phase={current_phase}, Queues={sum(raw_queues)}, "
                  f"Vehicles={vehicles_remaining}, Reward={reward:.2f}")
        
        # Optional: slow down for visualization
        if SLEEP_SECONDS > 0:
            time.sleep(SLEEP_SECONDS)

finally:
    traci.close()
    print("✅ Simulation finished and SUMO closed.")

# -----------------------------
# Print Evaluation Report
# -----------------------------
print("\n" + "="*70)
print("📊 DQN MODEL PERFORMANCE EVALUATION")
print("="*70)

summary = metrics.get_summary()

print(f"🎯 Overall Efficiency Score: {summary['efficiency_score']:.1f}/100")
print(f"🏆 Total Reward: {summary['total_reward']:.2f}")
print(f"📈 Average Reward per Step: {summary['avg_reward_per_step']:.3f}")
print(f"🚗 Average Queue Length: {summary['avg_queue_length']:.2f} vehicles")
print(f"🔄 Total Phase Changes: {summary['total_phase_changes']}")
print(f"🚦 Steps Completed: {summary['steps_completed']}")
print(f"✅ Vehicles Arrived: {summary['vehicles_arrived']}")
print(f"🚀 Vehicles Departed: {summary['vehicles_departed']}")

if summary['vehicles_departed'] > 0:
    completion_rate = summary['vehicles_arrived'] / summary['vehicles_departed'] * 100
    print(f"📊 Trip Completion Rate: {completion_rate:.1f}%")

print("\n💡 Performance Interpretation:")
if summary['efficiency_score'] >= 80:
    print("   🟢 EXCELLENT: Model is controlling traffic very effectively!")
    print("   ✨ The DQN has learned excellent traffic management strategies.")
elif summary['efficiency_score'] >= 60:
    print("   🟡 GOOD: Model shows solid traffic control performance.")
    print("   👍 The DQN has learned reasonable traffic management.")
elif summary['efficiency_score'] >= 40:
    print("   🟠 FAIR: Model performance is moderate, room for improvement.")
    print("   🔧 Consider more training episodes or hyperparameter tuning.")
elif summary['efficiency_score'] >= 20:
    print("   🟠 POOR: Model needs significant improvement.")
    print("   🔄 More training episodes or different reward function may help.")
else:
    print("   🔴 VERY POOR: Model is not effectively controlling traffic.")
    print("   ❗ Check training process and model architecture.")

print("\n🔍 Troubleshooting Tips:")
print("   • If efficiency is low, try training for more episodes")
print("   • Check if your traffic demand matches training conditions") 
print("   • Verify detector and traffic light IDs are correct")
print("   • Compare with fixed-time controller baseline")

print("="*70)