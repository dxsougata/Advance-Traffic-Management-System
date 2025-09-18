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

# SUMO configuration file
SUMO_CFG = "mlsumo.sumocfg"
SLEEP_SECONDS = 0.05  # For GUI visualization (set to 0 for max speed)

# -----------------------------
# Static Controller Parameters
# -----------------------------
# Fixed timing plan - you can adjust these values
PHASE_DURATIONS = {
    0: 30,  # Phase 0: 30 seconds (e.g., North-South green)
    1: 5,   # Phase 1: 5 seconds  (e.g., North-South yellow)
    2: 25,  # Phase 2: 25 seconds (e.g., East-West green)
    3: 5    # Phase 3: 5 seconds  (e.g., East-West yellow)
}

TOTAL_CYCLE_TIME = sum(PHASE_DURATIONS.values())  # Complete cycle time
print(f"🚦 Static controller cycle time: {TOTAL_CYCLE_TIME} seconds")

# -----------------------------
# SUMO Detector and Traffic Light IDs (SAME AS DQN)
# -----------------------------
DETECTORS = ["Node1-2-EB-0", "Node1-2-EB-1", "Node2-7-SB-0", "Node2-7-SB-1",
             "Node2-3-EB-0", "Node2-3-EB-1", "Node2-5-NB-0", "Node2-5-NB-1"]

LANES = ["Node1-2-EB_0", "Node1-2-EB_1", "Node2-7-SB_0", "Node2-7-SB_1",
         "Node2-3-EB_0", "Node2-3-EB_1", "Node2-5-NB_0", "Node2-5-NB_1"]

TLS_ID = "J2"


# -----------------------------
# Helper Functions (SAME AS DQN EVALUATION)
# -----------------------------
def safe_get(func, *args, default=0):
    """Safe wrapper for TraCI calls"""
    try:
        result = func(*args)
        return result if result is not None else default
    except traci.TraCIException:
        return default

def get_reward():
    """Calculate reward using same function as DQN for fair comparison"""
    try:
        # Get raw traffic metrics
        total_waiting = sum([safe_get(traci.lane.getWaitingTime, lane) for lane in LANES])
        total_vehicles = sum([safe_get(traci.lanearea.getLastStepVehicleNumber, det) for det in DETECTORS])
        halting_vehicles = sum([safe_get(traci.lanearea.getLastStepHaltingNumber, det) for det in DETECTORS])
        
        # Get throughput metrics
        arrived_last_step = traci.simulation.getArrivedNumber() 
        
        # Calculate reward components (SAME AS DQN)
        throughput_reward = arrived_last_step * 20
        queue_penalty = total_vehicles * 1.0
        wait_penalty = total_waiting * 0.1
        halt_penalty = halting_vehicles * 5.0
        flow_bonus = max(0, 50 - total_vehicles) * 0.5
        
        reward = throughput_reward + flow_bonus - queue_penalty - wait_penalty - halt_penalty
        return reward
        
    except traci.TraCIException:
        return -10

def get_current_phase():
    """Get current traffic light phase"""
    try:
        return traci.trafficlight.getPhase(TLS_ID)
    except traci.TraCIException:
        return 0

def set_phase(phase):
    """Set traffic light phase"""
    try:
        traci.trafficlight.setPhase(TLS_ID, phase)
        return True
    except traci.TraCIException:
        return False

# -----------------------------
# Static Controller Logic
# -----------------------------
class StaticController:
    def __init__(self, phase_durations):
        self.phase_durations = phase_durations
        self.phases = list(phase_durations.keys())
        self.current_phase_index = 0
        self.phase_start_time = 0
        self.total_phase_changes = 0
        
    def get_current_target_phase(self):
        """Get the phase that should be active right now"""
        return self.phases[self.current_phase_index]
    
    def should_switch_phase(self, current_step):
        """Check if it's time to switch to next phase"""
        current_phase = self.phases[self.current_phase_index]
        time_in_phase = current_step - self.phase_start_time
        
        if time_in_phase >= self.phase_durations[current_phase]:
            return True
        return False
    
    def switch_to_next_phase(self, current_step):
        """Switch to the next phase in the cycle"""
        self.current_phase_index = (self.current_phase_index + 1) % len(self.phases)
        self.phase_start_time = current_step
        self.total_phase_changes += 1
        
        new_phase = self.phases[self.current_phase_index]
        success = set_phase(new_phase)
        
        if success:
            print(f"🔄 Static controller: Switched to phase {new_phase}")
        
        return success
    
    def update(self, current_step):
        """Update controller - call this every simulation step"""
        if self.should_switch_phase(current_step):
            self.switch_to_next_phase(current_step)

# -----------------------------
# Evaluation Metrics (SAME AS DQN)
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
        
    def update(self, step, current_phase, reward):
        self.step_count = step
        self.rewards.append(reward)
        
        # Count phase changes
        if self.last_phase is not None and self.last_phase != current_phase:
            self.phase_changes += 1
        self.last_phase = current_phase
        
        # Get queue lengths
        raw_queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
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
# Run Static Controller Evaluation
# -----------------------------
TOTAL_STEPS = 1000
metrics = TrafficMetrics()

print("🚦 Starting Static Controller Evaluation...")
print("📊 Fixed timing plan:")
for phase, duration in PHASE_DURATIONS.items():
    print(f"   Phase {phase}: {duration} seconds")

# Initialize static controller
controller = StaticController(PHASE_DURATIONS)

# Start SUMO
traci.start(["sumo-gui", "-c", SUMO_CFG, "--step-length", "1", "--no-step-log"])

try:
    print("🎯 Starting evaluation loop...")
    
    # Set initial phase
    initial_phase = controller.get_current_target_phase()
    set_phase(initial_phase)
    print(f"🟢 Starting with phase {initial_phase}")
    
    total_reward = 0
    
    for step in range(TOTAL_STEPS):
        # Check if simulation should continue
        if traci.simulation.getMinExpectedNumber() == 0:
            print(f"🏁 No more vehicles at step {step}. Ending evaluation.")
            break
        
        # Update static controller (handles phase switching)
        controller.update(step)
        
        # Advance simulation
        traci.simulationStep()
        
        # Calculate reward
        reward = get_reward()
        total_reward += reward
        
        # Update metrics
        current_phase = get_current_phase()
        metrics.update(step, current_phase, reward)
        
        # Progress logging
        if step % 100 == 0:
            raw_queues = [safe_get(traci.lanearea.getLastStepVehicleNumber, d) for d in DETECTORS]
            vehicles_remaining = traci.simulation.getMinExpectedNumber()
            time_in_phase = step - controller.phase_start_time
            print(f"📈 Step {step}: Phase={current_phase} (for {time_in_phase}s), "
                  f"Queues={sum(raw_queues)}, Vehicles={vehicles_remaining}, Reward={reward:.2f}")
        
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
print("📊 STATIC CONTROLLER PERFORMANCE EVALUATION")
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

print(f"\n⏰ Timing Plan Used:")
print(f"   🔄 Complete cycle time: {TOTAL_CYCLE_TIME} seconds")
print(f"   📊 Expected cycles in simulation: {TOTAL_STEPS / TOTAL_CYCLE_TIME:.1f}")
print(f"   ✅ Actual phase changes: {controller.total_phase_changes}")

print("\n💡 Performance Interpretation:")
if summary['efficiency_score'] >= 80:
    print("   🟢 EXCELLENT: Static controller is performing very well!")
elif summary['efficiency_score'] >= 60:
    print("   🟡 GOOD: Static controller shows solid performance.")
elif summary['efficiency_score'] >= 40:
    print("   🟠 FAIR: Static controller performance is moderate.")
elif summary['efficiency_score'] >= 20:
    print("   🟠 POOR: Static controller needs timing adjustments.")
else:
    print("   🔴 VERY POOR: Static timing plan is not suitable for this traffic.")

print("\n🔍 Static Controller Characteristics:")
print("   • Predictable timing - same pattern every cycle")
print("   • No adaptation to traffic conditions")
print("   • Simple implementation and maintenance")
print("   • May cause inefficiencies during low/high traffic periods")

print("\n⚖️ Comparison Notes:")
print("   📊 Compare these results with your DQN model:")
print("   🤖 DQN Efficiency Score: 86.3/100")
print(f"   🚦 Static Efficiency Score: {summary['efficiency_score']:.1f}/100")
if summary['efficiency_score'] < 86.3:
    improvement = 86.3 - summary['efficiency_score']
    print(f"   📈 DQN provides {improvement:.1f} point improvement!")
else:
    print("   🤔 Interesting - static controller performing surprisingly well!")

print("="*70)

# -----------------------------
# Save Results for Comparison
# -----------------------------
print(f"\n💾 Static Controller Results Summary:")
print(f"Efficiency: {summary['efficiency_score']:.1f}, "
      f"Avg Queue: {summary['avg_queue_length']:.1f}, "
      f"Completion Rate: {summary['vehicles_arrived']/max(1,summary['vehicles_departed'])*100:.1f}%")