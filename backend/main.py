from fastapi import FastAPI
import traci
import numpy as np
from dqn_agent import DQNAgent
from sumo_env import SumoEnvironment
app=FastAPI()
env = SumoEnvironment()
state_size = len(env.INCOMING_LANES)*2
action_size = 2
agent = DQNAgent(state_size, action_size)

@app.on_event("startup")
def start_sumo():
    env.start()

def get_trafficLight_Status():
    junctionIDs = traci.trafficlight.getIDList()
    state = {}
    for trafficLight in junctionIDs:
        initial_phase = traci.trafficlight.getPhase(trafficLight)
        lanes = traci.trafficlight.getControlledLanes(trafficLight)
        lane_data = {}
        for lane in lanes:
            lane_capacity = 10
            vehicle_count = traci.lane.getLastStepVehicleNumber(lane)
            avg_speed = traci.lane.getLastStepMeanSpeed(lane)
            congestion_per = (vehicle_count/lane_capacity)*100
            if congestion_per < 30:
                congestion_level = "Low"
            elif 30 <= congestion_per < 70:
                congestion_level = "Medium"
            else:
                congestion_level = "High"
            lane_data[lane] = {"Vehicle Count":vehicle_count, "Average Speed":avg_speed, "Congestion Level":congestion_level}
        state[trafficLight] = {"Phase":initial_phase, "Lanes Data": lane_data}
    return state

def action_chosen(state_vector): # ML Model Integration 
    return agent.choose_action(np.array(state_vector))
    
def apply_action(action): # return action to SUMO Environment in RLAgent file
    return env.step(action)
        
@app.get("/step") # API Endpoint to perform a simulation step
def Simulation_Step():
    state = get_trafficLight_Status()
    state_vector = []
    for tl_state in state.values():
        lanes = tl_state["lane_data"]
        for lane in lanes.values():
            state_vector.append(lane["Vehicle_Count"])
            state_vector.append(lane["Average Speed"])
    state_vector = np.array(state_vector).reshape(1,-1)
    action = action_chosen(state_vector)
    next_state_vector,reward,done = apply_action(action)
    agent.learn(state_vector, action, reward, next_state_vector, done, batch_size=32)
    return {"State":state, "Actions Perfomed":int(action),"Reward": float(reward),"Done":bool(done), "Time Stamp": float(traci.simulation.getTime())}

@app.on_event("shutdown")
def shutdown_sumo():
    env.close()