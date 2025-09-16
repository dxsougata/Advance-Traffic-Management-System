package com.TrafficManagement.Trafficmanagement.service;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
@Service
public class STSService 
{
    private final RestTemplate restTemplate = new RestTemplate();
    String url = "http://localhost:5000/step";
    public TrafficLightState getSimulationStatus() 
    {
        return restTemplate.getForObject(url,SimulationResponse.class);
    }
}
