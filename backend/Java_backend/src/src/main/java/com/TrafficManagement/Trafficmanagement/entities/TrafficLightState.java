package com.TrafficManagement.Trafficmanagement.entities;
import java.util.Map;
public class TrafficLightState 
{
    private int phase;
    private Map<String, LaneState> lanesData;
    public TrafficLightState(int phase, Map<String, LaneState> lanesData) {
        this.phase = phase;
        this.lanesData = lanesData;
    }
    public int getPhase() {
        return phase;
    }
    public void setPhase(int phase) {
        this.phase = phase;
    }
    public Map<String, LaneState> getLanesData() {
        return lanesData;
    }
    public void setLanesData(Map<String, LaneState> lanesData) {
        this.lanesData = lanesData;
    }
}
