package com.TrafficManagement.Trafficmanagement.entities;

public class Action {
    private int OptimalLaneChosen;
    private int Duration;

    public Action(int optimalLaneChosen, int duration) {
        this.OptimalLaneChosen = optimalLaneChosen;
        this.Duration = duration;
    }

    public int getOptimalLaneChosen() {
        return OptimalLaneChosen;
    }

    public void setOptimalLaneChosen(int optimalLaneChosen) {
        this.OptimalLaneChosen = optimalLaneChosen;
    }

    public int getDuration() {
        return Duration;
    }

    public void setDuration(int duration) {
        this.Duration = duration;
    }
}
