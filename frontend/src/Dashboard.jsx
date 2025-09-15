
import React, { useState, useEffect } from 'react';

const TrafficLightIcon = ({ status }) => {
  const colorMap = {
    green: 'bg-green-500 shadow-[0_0_10px_2px_rgba(34,197,94,0.7)]',
    yellow: 'bg-yellow-400 shadow-[0_0_10px_2px_rgba(250,204,21,0.7)]',
    red: 'bg-red-500 shadow-[0_0_10px_2px_rgba(239,68,68,0.7)]',
  };
  const color = colorMap[status] || 'bg-gray-400';
  return <div className={`w-4 h-4 rounded-full ${color} transition-all duration-300`}></div>;
};

const IntersectionCard = ({ intersection }) => {
  const { name, vehicleCount, avgSpeed, status, signals } = intersection;
  const getStatusColor = () => {
    switch (status) {
      case 'Congested': return 'border-red-500/80';
      case 'Moderate': return 'border-yellow-400/80';
      case 'Flowing': return 'border-green-500/80';
      default: return 'border-slate-600';
    }
  };
  return (
    <div className={`bg-slate-800/60 p-5 rounded-2xl shadow-lg backdrop-blur-sm border ${getStatusColor()} transform hover:-translate-y-1 transition-all duration-300`}>
      <h3 className="text-xl font-bold text-sky-300 mb-3">{name}</h3>
      <div className="space-y-3 text-slate-200">
        <div className="flex justify-between items-center bg-slate-700/50 p-2 rounded-lg">
          <span className="font-semibold">Status:</span>
          <span className={`px-3 py-1 text-sm font-bold rounded-full ${ status === 'Congested' ? 'bg-red-500/30 text-red-300' : status === 'Moderate' ? 'bg-yellow-500/30 text-yellow-300' : 'bg-green-500/30 text-green-300'}`}>{status}</span>
        </div>
        <div className="flex justify-between items-center bg-slate-700/50 p-2 rounded-lg">
          <span className="font-semibold">Vehicle Count:</span>
          <span className="text-lg font-mono bg-slate-900 px-2 rounded">{vehicleCount}</span>
        </div>
        <div className="flex justify-between items-center bg-slate-700/50 p-2 rounded-lg">
          <span className="font-semibold">Average Speed:</span>
          <span className="text-lg font-mono bg-slate-900 px-2 rounded">{avgSpeed} km/h</span>
        </div>
      </div>
      <div className="mt-4 pt-4 border-t border-slate-700">
        <h4 className="font-semibold text-slate-300 mb-2 text-center">Live Signals</h4>
        <div className="grid grid-cols-2 gap-3 text-center">
            <div className="flex items-center justify-center gap-2 p-2 bg-slate-700/50 rounded-lg"><TrafficLightIcon status={signals.north} /> <span>North</span></div>
            <div className="flex items-center justify-center gap-2 p-2 bg-slate-700/50 rounded-lg"><TrafficLightIcon status={signals.south} /> <span>South</span></div>
            <div className="flex items-center justify-center gap-2 p-2 bg-slate-700/50 rounded-lg"><TrafficLightIcon status={signals.east} /> <span>East</span></div>
            <div className="flex items-center justify-center gap-2 p-2 bg-slate-700/50 rounded-lg"><TrafficLightIcon status={signals.west} /> <span>West</span></div>
        </div>
      </div>
    </div>
  );
};

// It now receives an 'onBack' function
const Dashboard = ({ onBack }) => {
  const [intersections, setIntersections] = useState([
    { id: 1, name: 'Main St & Park Ave', vehicleCount: 45, avgSpeed: 15, status: 'Congested', signals: { north: 'green', south: 'green', east: 'red', west: 'red' } },
    { id: 2, name: 'Oak Rd & 2nd St', vehicleCount: 22, avgSpeed: 35, status: 'Flowing', signals: { north: 'red', south: 'red', east: 'green', west: 'green' } },
    { id: 3, name: 'Cedar Blvd & Maple Dr', vehicleCount: 35, avgSpeed: 25, status: 'Moderate', signals: { north: 'green', south: 'green', east: 'red', west: 'red' } },
    { id: 4, name: 'Elm St & Pine Ln', vehicleCount: 15, avgSpeed: 40, status: 'Flowing', signals: { north: 'red', south: 'red', east: 'green', west: 'green' } },
  ]);

  const [systemLog, setSystemLog] = useState(['[SYSTEM] AI Traffic Control Initialized.']);

  useEffect(() => {
    const interval = setInterval(() => {
      updateTrafficData();
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  const updateTrafficData = () => {
    setIntersections(prevIntersections =>
      prevIntersections.map(intersection => {
        const newVehicleCount = Math.floor(Math.random() * 60) + 5;
        const newAvgSpeed = Math.floor(Math.random() * 40) + 10;
        let newStatus = 'Flowing';
        if (newVehicleCount > 40 || newAvgSpeed < 20) { newStatus = 'Congested'; } 
        else if (newVehicleCount > 25) { newStatus = 'Moderate'; }
        const currentNorthStatus = intersection.signals.north;
        const newSignals = {
            north: currentNorthStatus === 'green' ? 'red' : 'green',
            south: currentNorthStatus === 'green' ? 'red' : 'green',
            east: currentNorthStatus === 'green' ? 'green' : 'red',
            west: currentNorthStatus === 'green' ? 'green' : 'red',
        };
        return { ...intersection, vehicleCount: newVehicleCount, avgSpeed: newAvgSpeed, status: newStatus, signals: newSignals };
      })
    );
    const randomIntersection = intersections[Math.floor(Math.random() * intersections.length)];
    const newLogEntry = `[AI] Signal timings adjusted for ${randomIntersection.name}.`;
    setSystemLog(prevLog => [newLogEntry, ...prevLog].slice(0, 10));
  };

  return (
    <div className="bg-slate-900 min-h-screen font-sans text-white p-4 sm:p-6 lg:p-8 animate-fade-in relative">
      {/* --- NEW: Back button --- */}
      <button 
        onClick={onBack} 
        className="absolute top-6 left-6 bg-slate-700/80 hover:bg-sky-500 text-white font-bold py-2 px-4 rounded-full transition-all duration-300 z-10 flex items-center gap-2 backdrop-blur-sm">
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16">
          <path fillRule="evenodd" d="M15 8a.5.5 0 0 0-.5-.5H2.707l3.147-3.146a.5.5 0 1 0-.708-.708l-4 4a.5.5 0 0 0 0 .708l4 4a.5.5 0 0 0 .708-.708L2.707 8.5H14.5A.5.5 0 0 0 15 8z"/>
        </svg>
        Back
      </button>

      <div className="max-w-7xl mx-auto">
        <header className="text-center mb-8">
            <h1 className="text-4xl sm:text-5xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-sky-400 to-blue-600">
                Smart Traffic Management System
            </h1>
            <p className="text-slate-400 mt-2">Real-Time Urban Congestion Dashboard</p>
        </header>
        <main className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-6">
            {intersections.map(intersection => (
              <IntersectionCard key={intersection.id} intersection={intersection} />
            ))}
          </div>
          <div className="lg:col-span-1 space-y-6">
            <div className="bg-slate-800/60 p-5 rounded-2xl shadow-lg backdrop-blur-sm border border-slate-600">
                <h3 className="text-xl font-bold text-sky-300 mb-3">System Status</h3>
                <div className="flex items-center justify-between p-3 bg-green-500/20 text-green-300 rounded-lg">
                    <span className="font-bold">AI Optimization</span>
                    <div className="flex items-center gap-2">
                         <div className="w-3 h-3 bg-green-400 rounded-full animate-pulse"></div>
                         <span>Active</span>
                    </div>
                </div>
            </div>
            <div className="bg-slate-800/60 p-5 rounded-2xl shadow-lg backdrop-blur-sm border border-slate-600">
                <h3 className="text-xl font-bold text-sky-300 mb-3">Real-time AI Log</h3>
                <div className="h-96 bg-slate-900/70 rounded-lg p-3 overflow-y-auto flex flex-col-reverse">
                    <ul className="space-y-2 text-sm font-mono text-slate-400">
                        {systemLog.map((log, index) => (
                          <li key={index} className="whitespace-pre-wrap animate-fade-in">{log}</li>
                        ))}
                    </ul>
                </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
};


export default Dashboard;
