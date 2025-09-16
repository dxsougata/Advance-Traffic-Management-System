import React, { useState, useEffect } from 'react';
import { ArrowLeft, Car, GaugeCircle, TrafficCone } from 'lucide-react';

const Dashboard = ({ onBack }) => {
  const [intersectionData, setIntersectionData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    // 🔌 Use the EventSource API to connect to your SSE stream
    const eventSource = new EventSource('http://localhost:8080/status/stream');

    // Handler for when the connection is successfully opened
    eventSource.onopen = () => {
      console.log("Connection to stream opened.");
      setError(null);
    };

    // ✨ Handler for receiving messages from the server
    eventSource.onmessage = (event) => {
      // The data from the server is a JSON string, so we parse it
      const parsedData = JSON.parse(event.data);
      setIntersectionData(parsedData);
    };

    // Handler for any errors with the connection
    eventSource.onerror = () => {
      console.error("EventSource failed.");
      setError("Lost connection to the traffic management system. Attempting to reconnect...");
      // The browser will automatically try to reconnect. If you want to stop it, you can close it here.
      // eventSource.close(); 
    };

    // 🧹 The cleanup function is crucial: it closes the connection when the component unmounts
    return () => {
      console.log("Closing connection to stream.");
      eventSource.close();
    };
  }, []); // The empty dependency array ensures this effect runs only once

  // --- The rest of your component's rendering logic remains the same ---

  const getStatusColor = (status) => (status === 'Congested' ? 'bg-red-600' : 'bg-green-600');
  const getSignalColor = (signalState) => (signalState === 'green' ? 'bg-green-500' : 'bg-red-500');

  if (error && !intersectionData) {
    return <div className="min-h-screen flex items-center justify-center text-red-400 text-xl">{error}</div>;
  }

  if (!intersectionData) {
    return (
      <div className="min-h-screen flex items-center justify-center text-white">
        Connecting to traffic stream...
      </div>
    );
  }

  const renderIntersectionCard = (name, data) => (
    !data ? null : (
      <div key={name} className="bg-gray-700/50 backdrop-blur-sm p-6 rounded-xl shadow-lg border border-gray-600/50 flex flex-col h-full">
        {/* Card content JSX is unchanged */}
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
          <span className="text-gray-400 text-sm flex items-center"><GaugeCircle className="w-4 h-4 mr-1" /> Avg Speed:</span>
          <span className="text-white text-md font-medium">{data.averageSpeed} km/h</span>
        </div>
        <div className="flex-grow bg-gray-800/50 p-4 rounded-lg border-gray-700/40 mt-auto">
          <h4 className="text-md font-semibold mb-3 text-green-300">Live Signals</h4>
          <div className="grid grid-cols-2 gap-3">
            {data.signals && Object.entries(data.signals).map(([direction, state]) => (
              <div key={direction} className="flex items-center justify-between bg-gray-700 p-2 rounded-md">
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
      {/* Header and other JSX is unchanged */}
      <div className="flex justify-between items-center mb-10">
        <button onClick={onBack} className="flex items-center text-gray-400 hover:text-green-400 transition-colors">
          <ArrowLeft className="w-5 h-5 mr-2" /> Back
        </button>
        <h1 className="text-4xl font-extrabold text-white text-center flex-grow">
          Smart Traffic Management System
        </h1>
        <div className="w-20"></div>
      </div>
      {error && <p className="text-center text-yellow-400 mb-4">{error}</p>}
      <p className="text-center text-gray-500 mb-12 text-lg">Real-Time Urban Congestion Dashboard</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-6xl mx-auto">
        {/* Assuming `intersectionData` now has the same shape as your previous state */}
        {Object.entries(intersectionData).map(([name, data]) => renderIntersectionCard(name, data))}
      </div>
    </div>
  );
};

export default Dashboard;