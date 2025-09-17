# dqn_agent_inference.py
import numpy as np
from tensorflow.keras.models import load_model

class DQNAgent:
    def __init__(self, state_size, action_size, model_path):
        self.state_size = state_size
        self.action_size = action_size
        # Load the trained DQN model
        # compile=False avoids legacy metric/loss deserialization issues (e.g., 'keras.metrics.mse')
        self.model = load_model(model_path, compile=False)

    def choose_action(self, state):
        """
        Chooses the best action (greedy) based on the current state.
        :param state: np.array with shape (1, state_size)
        :return: action index (0 = stay, 1 = switch)
        """
        q_values = self.model.predict(state, verbose=0)
        return int(np.argmax(q_values[0]))
