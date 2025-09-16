package com.TrafficManagement.Trafficmanagement.controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.RestController;
import java.util.Map;
@RestController
public class STSController
{
    @Autowired
    private STSService stsservice;
    @GetMapping("/hello")
    public String hello() {
        return "Hello from Traffic Management System! Welcome aboard.";
    }
    @GetMapping(value = "/status/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<SimulationResponse> streamStatus()
    {
        return Flux.interval(Duration.ofSeconds(2)).map(tick-> stsservice.getStep()).takeUntil(SimulationResponse::isDone);
    }
}
