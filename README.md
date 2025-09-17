# Online Continuous DQN for Traffic Signal Control (SUMO + TraCI)

## Overview
This project implements a **Deep Q-Network (DQN)** for **adaptive traffic signal control** using **SUMO** (Simulation of Urban Mobility) and **TraCI** (Traffic Control Interface). Unlike episodic training, this implementation is **fully online**, meaning the DQN updates at **every simulation step**, making it suitable for **real-time traffic optimization**.

The goal of the agent is to **minimize queue lengths** and **adaptively switch traffic lights** while ensuring traffic safety constraints, such as **minimum green time** for each phase.

---

## Features
- **Online Continuous Learning**: The model updates in real-time at every simulation step.  
- **Deep Q-Network (DQN)**: Approximates the Q-function for decision-making.  
- **Adaptive Traffic Light Control**: Dynamically chooses actions based on current traffic state.  
- **Mathematical Reward Function**: Encourages minimal congestion.  
- **Visualization**: Plots cumulative reward and total queue length over simulation steps.  
- **Python + SUMO + TraCI** integration.

---

## System Requirements
- **Python 3.10+**  
- **SUMO** (Simulation of Urban Mobility) installed  
- **TensorFlow 2.x**  
- **Matplotlib**  
- **NumPy**  
- Set environment variable `SUMO_HOME` pointing to your SUMO installation directory.

---

## Installation
1. Clone the repository:
```bash
git clone https://github.com/yourusername/online-dqn-traffic.git
cd online-dqn-traffic

```
---
## Install dependencies:
```python
pip install numpy matplotlib tensorflow
```
Ensure SUMO is installed and SUMO_HOME is set:
```python
export SUMO_HOME="/path/to/sumo"
```

## SUMO Configuration:
The simulation uses a SUMO configuration file (mlsumo.sumocfg) defining the traffic network, routes, and detectors
```python
Sumo_config = [
    'sumo',
    '-c', 'mlsumo.sumocfg',
    '--step-length', '1'
]
traci.start(Sumo_config)

```
--step-length 1 ensures 1-second simulation steps.

Connection is managed via TraCI.
---
## Reinforcement Learning Setup

### State Representation
The state vector is defined as:

s_t = [q_EB_0, q_EB_1, q_SB_0, q_SB_1, phi_t]
```bash

Where:
- `q_EB_0, q_EB_1` = eastbound lane queue lengths  
- `q_SB_0, q_SB_1` = southbound lane queue lengths  
- `phi_t` = current traffic light phase index

### Action Space
Discrete action space:

```
A = {0, 1}
```bash


- 0: Keep current phase  
- 1: Switch to next phase

### Reward Function
The reward is designed to penalize congestion:



```
r_t = - (q_EB_0 + q_EB_1 + q_SB_0 + q_SB_1)
```bash

Where `q_i` is the queue length in lane `i` at time step `t`.

### DQN Update Rule
The Q-values are updated online using the single-step Q-learning formula:

```
Q(s_t, a_t) <- Q(s_t, a_t) + alpha * [ r_t + gamma * max_a' Q(s_{t+1}, a') - Q(s_t, a_t) ]
```bash

Where:
- `s_t, a_t` = current state and action  
- `r_t` = reward  
- `alpha` = learning rate  
- `gamma` = discount factor for future rewards  
- `s_{t+1}` = next state  
- `max_a' Q(s_{t+1}, a')` = maximum predicted Q-value for the next state

```
## DQN Model Architecture

Input Layer: 5 features (queues + phase)

Hidden Layers: 2 fully connected layers with 24 neurons each, ReLU activation

Output Layer: 2 neurons (Q-values for each action) with linear activation
```python

Where:
def build_model(state_size, action_size):
    model = keras.Sequential([
        layers.Input(shape=(state_size,)),
        layers.Dense(24, activation='relu'),
        layers.Dense(24, activation='relu'),
        layers.Dense(action_size, activation='linear')
    ])
    model.compile(loss='mse',
                  optimizer=keras.optimizers.Adam(learning_rate=0.001))
    return model

```
## Training Procedure

1. **Initialize** the simulation and DQN model.

2. For each simulation step `t` from 1 to `TOTAL_STEPS`:

   - **Observe** the current state `state_t` from lane detectors and the traffic light.

   - **Choose action** `action_t` using an epsilon-greedy policy:

     ```python
     if random() < EPSILON:
         action_t = random choice from ACTIONS
     else:
         action_t = argmax_a Q(state_t, a)
     ```

   - **Apply action** respecting `MIN_GREEN_STEPS` (minimum green time constraint).

   - **Advance the simulation** by one step:

     ```python
     traci.simulationStep()
     ```

   - **Observe new state** `state_t+1` and **compute reward** `reward_t`:

     ```
     reward_t = - (q_EB_0 + q_EB_1 + q_SB_0 + q_SB_1)
     ```

   - **Update DQN weights** using the online Q-learning formula:

     ```
     Q(state_t, action_t) <- Q(state_t, action_t) 
                             + ALPHA * [reward_t + GAMMA * max_a' Q(state_t+1, a') - Q(state_t, action_t)]
     ```

   - **Record metrics**: cumulative reward and total queue length for visualization.

3. **Repeat** until all `TOTAL_STEPS` are completed.

   ## Visualization

After training, the script generates two key plots:

1. **Cumulative Reward over Steps**  
2. **Total Queue Length over Steps**

```python
# Plot Cumulative Reward
plt.figure(figsize=(10, 6))
plt.plot(step_history, reward_history, marker='o', linestyle='-', label="Cumulative Reward")
plt.xlabel("Simulation Step")
plt.ylabel("Cumulative Reward")
plt.title("RL Training (DQN): Cumulative Reward over Steps")
plt.legend()
plt.grid(True)
plt.show()

# Plot Total Queue Length
plt.figure(figsize=(10, 6))
plt.plot(step_history, queue_history, marker='o', linestyle='-', label="Total Queue Length")
plt.xlabel("Simulation Step")
plt.ylabel("Total Queue Length")
plt.title("RL Training (DQN): Queue Length over Steps")
plt.legend()
plt.grid(True)
plt.show()
```
## Saving and Loading Model

```python
dqn_model.save("trained_dqn_model.h5")
```
## Load the saved model:
```python
from tensorflow.keras.models import load_model
dqn_model = load_model("trained_dqn_model.h5")
```
## References
RoadwayVR
<br>
Mnih, V., et al., Playing Atari with Deep Reinforcement Learning, 2013.
<br>
Krajzewicz, D., et al., SUMO – Simulation of Urban Mobility, 2012.
<br>
SUMO TraCI Documentation: https://sumo.dlr.de/docs/TraCI.html
