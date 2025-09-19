import React, { useState, useEffect } from 'react';
import { ArrowLeft, Car, GaugeCircle, TrafficCone } from 'lucide-react';

const Dashboard = ({ onBack, user }) => {
    const [intersectionData, setIntersectionData] = useState(null);
    const [error, setError] = useState(null);

    useEffect(() => {
        let eventSource;

        const connectStream = () => {
            eventSource = new EventSource("http://localhost:8000/status/stream");

            eventSource.onopen = () => {
                console.log("✅ Connected to traffic stream");
                setError(null);
            };

            eventSource.onmessage = (event) => {
                try {
                    const parsedData = JSON.parse(event.data);
                    setIntersectionData(parsedData);
                } catch (e) {
                    console.error("❌ Error parsing SSE data:", e);
                }
            };

            eventSource.onerror = () => {
                console.error("❌ SSE connection failed. Reconnecting...");
                setError("Lost connection to the traffic management system. Reconnecting...");
                eventSource.close();
                setTimeout(connectStream, 3000);
            };
        };

        connectStream();

        return () => {
            console.log("🔌 Closing SSE connection");
            if (eventSource) eventSource.close();
        };
    }, []);

    const getStatusColor = (status) => {
        if (status === 'High') return 'bg-red-600';
        if (status === 'Medium') return 'bg-yellow-500';
        return 'bg-green-600';
    };

    const getSignalColor = (signalState) => {
        const s = String(signalState || '').toLowerCase();
        if (s === 'green') return 'bg-green-500';
        if (s === 'yellow' || s === 'amber') return 'bg-yellow-400';
        return 'bg-red-500';
    };

    if (error && !intersectionData) {
        return (
            <div className="min-h-screen flex items-center justify-center text-red-400 text-xl">
                {error}
            </div>
        );
    }

    if (!intersectionData) {
        return (
            <div className="min-h-screen flex items-center justify-center text-white">
                Connecting to traffic stream...
            </div>
        );
    }

    const renderIntersectionCard = (name, data) => {
        // Create a new object with the swapped keys
        const swappedSignals = {};
        for (const [key, value] of Object.entries(data.signals)) {
            if (key === 'North-South') {
                swappedSignals['East-West'] = value;
            } else if (key === 'East-West') {
                swappedSignals['North-South'] = value;
            } else {
                swappedSignals[key] = value;
            }
        }

        return (
            <div
                key={name}
                className="bg-gray-700/50 backdrop-blur-sm p-6 rounded-xl shadow-lg border border-gray-600/50 flex flex-col h-full"
            >
                <h3 className="text-xl font-semibold mb-4 text-white flex items-center">
                    <TrafficCone className="w-5 h-5 text-green-400 mr-2" /> {name}
                </h3>
                {/* Status */}
                <div className="flex items-center justify-between mb-3">
                    <span className="text-gray-400 text-sm">Status:</span>
                    <span
                        className={`${getStatusColor(data.status)} text-white text-xs font-bold px-2 py-1 rounded-full`}
                    >
                        {data.status}
                    </span>
                </div>
                {/* Vehicle Count */}
                <div className="flex items-center justify-between mb-3">
                    <span className="text-gray-400 text-sm flex items-center">
                        <Car className="w-4 h-4 mr-1" /> Vehicle Count:
                    </span>
                    <span className="text-white text-md font-medium">{data.vehicleCount}</span>
                </div>
                {/* Average Speed */}
                <div className="flex items-center justify-between mb-6">
                    <span className="text-gray-400 text-sm flex items-center">
                        <GaugeCircle className="w-4 h-4 mr-1" /> Avg Speed:
                    </span>
                    <span className="text-white text-md font-medium">{data.averageSpeed} km/h</span>
                </div>
                {/* Live Signals */}
                <div className="flex-grow bg-gray-800/50 p-4 rounded-lg border-gray-700/40 mt-auto">
                    <h4 className="text-md font-semibold mb-3 text-green-300">Live Signals</h4>
                    <div className="grid grid-cols-2 gap-3">
                        {/* Map over the swapped signals object */}
                        {Object.entries(swappedSignals).map(([direction, state]) => {
                            const colorClass = getSignalColor(state);
                            const label = String(state || '').toUpperCase();
                            return (
                                <div
                                    key={direction}
                                    className="flex items-center justify-between bg-gray-700 p-2 rounded-md"
                                >
                                    <span className="text-gray-300 text-sm">{direction}</span>
                                    <div className="flex items-center gap-2">
                                        <span className={`w-3 h-3 rounded-full ${colorClass}`}></span>
                                        <span className="text-xs text-gray-300">{label}</span>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            </div>
        );
    };

    return (
        <div className="min-h-screen p-8 text-white font-sans">
            {/* Header */}
            <div className="flex justify-between items-center mb-10">
                <button
                    onClick={onBack}
                    className="flex items-center text-gray-400 hover:text-green-400 transition-colors"
                >
                    <ArrowLeft className="w-5 h-5 mr-2" /> Back
                </button>
                <h1 className="text-4xl font-extrabold text-white text-center flex-grow">
                    Smart Traffic Management System
                </h1>
                {user && (
                    <div className="ml-4 text-right">
                        <div className="text-sm text-gray-300">Signed in as</div>
                        <div className="text-white font-semibold">{user.name || user.email_id}</div>
                    </div>
                )}
                <div className="w-20"></div>
            </div>
            {error && <p className="text-center text-yellow-400 mb-4">{error}</p>}
            <p className="text-center text-gray-500 mb-12 text-lg">
                Real-Time Urban Congestion Dashboard
            </p>
            {/* Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-6xl mx-auto">
                {Object.entries(intersectionData).map(([name, data]) =>
                    renderIntersectionCard(name, data)
                )}
            </div>
        </div>
    );
};

export default Dashboard;