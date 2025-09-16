package com.TrafficManagement.Trafficmanagement.entities;
import java.util.Map;

public class SimulationResponse 
{
    private Map<String, TrafficLightState> state;
    private Map<String, Action> actions;
    private double TimeStamp;

    public SimulationResponse(Map<String, TrafficLightState> state, Map<String, Action> actions, double timeStamp) {
        this.state = state;
        this.actions = actions;
        this.TimeStamp = timeStamp;
    }

    public Map<String, TrafficLightState> getState() {
        return state;
    }

    public void setState(Map<String, TrafficLightState> state) {
        this.state = state;
    }

    public Map<String, Action> getActions() {
        return actions;
    }

    public void setActions(Map<String, Action> actions) {
        this.actions = actions;
    }

    public double getTimeStamp() {
        return TimeStamp;
    }

    public void setTimeStamp(double timeStamp) {
        this.TimeStamp = timeStamp;
    }
}
