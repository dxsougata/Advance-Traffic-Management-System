package com.TrafficManagement.Trafficmanagement.entities;

public class LaneState 
{
    private int vehicle_count;
    private int avg_speed;

    public LaneState(int vehicle_count, int avg_speed) {
        this.vehicle_count = vehicle_count;
        this.avg_speed = avg_speed;
    }

    public int getVehicle_count() {
        return vehicle_count;
    }

    public void setVehicle_count(int vehicle_count) {
        this.vehicle_count = vehicle_count;
    }

    public int getAvg_speed() {
        return avg_speed;
    }

    public void setAvg_speed(int avg_speed) {
        this.avg_speed = avg_speed;
    }
}
