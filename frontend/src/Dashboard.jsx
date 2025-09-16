import React, { useState, useEffect } from 'react';
// FIXED: Changed 'Speedometer' to the correct icon name 'GaugeCircle'
import { ArrowLeft, Car, GaugeCircle, TrafficCone } from 'lucide-react';

const Dashboard = ({ onBack }) => {
  const [intersectionData, setIntersectionData] = useState({
    'Main St & Park Ave': {
      status: 'Congested',
      vehicleCount: 18,
      averageSpeed: 10,
      signals: { North: 'red', South: 'green', East: 'red', West: 'green' }
    },
    'Oak Rd & 2nd St': {
      status: 'Flowing',
      vehicleCount: 5,
      averageSpeed: 34,
      signals: { North: 'green', South: 'red', East: 'green', West: 'red' }
    },
  });

  useEffect(() => {
    const interval = setInterval(() => {
      setIntersectionData(prevData => {
        const newData = JSON.parse(JSON.stringify(prevData));
        Object.keys(newData).forEach(intersection => {
          const signals = newData[intersection].signals;
          newData[intersection].signals = {
            North: signals.North === 'red' ? 'green' : 'red',
            South: signals.South === 'red' ? 'green' : 'red',
            East: signals.East === 'red' ? 'green' : 'red',
            West: signals.West === 'red' ? 'green' : 'red',
          };
        });
        return newData;
      });
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status) => (status === 'Congested' ? 'bg-red-600' : 'bg-green-600');
  const getSignalColor = (signalState) => (signalState === 'green' ? 'bg-green-500' : 'bg-red-500');

  if (!intersectionData) {
    return (
      <div className="min-h-screen flex items-center justify-center text-white">
        Loading Dashboard...
      </div>
    );
  }

  const renderIntersectionCard = (name, data) => (
    !data ? null : (
      <div key={name} className="bg-gray-800/60 p-6 rounded-xl shadow-lg border border-gray-700/50 flex flex-col h-full">
        <h3 className="text-xl font-semibold mb-4 text-white flex items-center">
          <TrafficCone className="w-5 h-5 text-green-400 mr-2" /> {name}
        </h3>
        <div className="flex items-center justify-between mb-3">
          <span className="text-gray-400 text-sm">Status:</span>
          <span className={`${getStatusColor(data.status)} text-white text-xs font-bold px-2 py-1 rounded-full`}>
            {data.status}
          </span>
        </div>
        <div className="flex items-center justify-between mb-3">
          <span className="text-gray-400 text-sm flex items-center"><Car className="w-4 h-4 mr-1" /> Vehicle Count:</span>
          <span className="text-white text-md font-medium">{data.vehicleCount}</span>
        </div>
        <div className="flex items-center justify-between mb-6">
          {/* FIXED: Using the correct GaugeCircle component here */}
          <span className="text-gray-400 text-sm flex items-center"><GaugeCircle className="w-4 h-4 mr-1" /> Avg Speed:</span>
          <span className="text-white text-md font-medium">{data.averageSpeed} km/h</span>
        </div>
        <div className="flex-grow bg-gray-900/50 p-4 rounded-lg border border-gray-700/40 mt-auto">
          <h4 className="text-md font-semibold mb-3 text-green-300">Live Signals</h4>
          <div className="grid grid-cols-2 gap-3">
            {data.signals && Object.entries(data.signals).map(([direction, state]) => (
              <div key={direction} className="flex items-center justify-between bg-gray-700/40 p-2 rounded-md">
                <span className="text-gray-300 text-sm">{direction}</span>
                <span className={`w-3 h-3 rounded-full ${getSignalColor(state)}`}></span>
              </div>
            ))}
          </div>
        </div>
      </div>
    )
  );

  return (
    <div className="min-h-screen p-8 text-white font-sans">
      <div className="flex justify-between items-center mb-10">
        <button onClick={onBack} className="flex items-center text-gray-400 hover:text-green-400 transition-colors">
          <ArrowLeft className="w-5 h-5 mr-2" /> Back
        </button>
        <h1 className="text-4xl font-extrabold text-white text-center flex-grow">
          Smart Traffic Management System
        </h1>
        <div className="w-20"></div>
      </div>
      <p className="text-center text-gray-500 mb-12 text-lg">Real-Time Urban Congestion Dashboard</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-6xl mx-auto">
        {Object.entries(intersectionData).map(([name, data]) => renderIntersectionCard(name, data))}
      </div>
    </div>
  );
};

export default Dashboard;