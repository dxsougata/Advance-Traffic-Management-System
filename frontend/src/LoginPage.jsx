import React from 'react';

// The 'onGetStarted' and 'onLogin' props are functions passed from App.jsx
const LoginPage = ({ onGetStarted, onLogin }) => {
  return (
    <div className="min-h-screen bg-[#0d1a0f] text-white font-sans flex items-center justify-center p-4 relative overflow-hidden">
      {/* Background radial gradient for the green glow effect */}
      <div className="absolute top-1/2 left-1/2 w-[80vw] h-[80vh] bg-green-900/40 rounded-full -translate-x-1/2 -translate-y-1/2 blur-3xl opacity-50"></div>
      
      <div className="container mx-auto grid grid-cols-1 md:grid-cols-2 gap-16 items-center z-10">
        
        {/* Left Side: Title and Get Started Button */}
        <div className="text-center md:text-left animate-fade-in-left">
          <h2 className="text-lg text-green-300 uppercase tracking-widest">Smart Traffic</h2>
          <h1 className="text-5xl md:text-7xl font-extrabold my-3 leading-tight">
            Management System
          </h1>
          <button 
            onClick={onGetStarted}
            className="mt-6 bg-slate-100 text-black font-bold py-3 px-8 rounded-full text-lg hover:bg-green-400 transition-all duration-300 transform hover:scale-105"
          >
            Get Started
          </button>
        </div>

        {/* Right Side: Login Form */}
        <div className="bg-white/10 backdrop-blur-md p-8 rounded-2xl shadow-2xl border border-white/20 animate-fade-in-right">
          <h3 className="text-3xl font-bold mb-6 text-center text-green-300">Login</h3>
          <form className="space-y-6">
            <div>
              <label htmlFor="userid" className="block text-sm font-medium text-slate-300">User ID</label>
              <input 
                type="text" 
                id="userid" 
                className="mt-1 block w-full bg-black/30 border border-slate-600 rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-green-500"
              />
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-300">Password</label>
              <input 
                type="password" 
                id="password" 
                className="mt-1 block w-full bg-black/30 border border-slate-600 rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-green-500"
              />
            </div>
            <button 
              onClick={(e) => {
                e.preventDefault(); // Prevent form submission
                onLogin();
              }}
              className="w-full bg-green-600 hover:bg-green-700 text-white font-bold py-3 px-4 rounded-lg text-lg transition-all duration-300 transform hover:scale-105"
            >
              Login
            </button>
          </form>
        </div>

      </div>
    </div>
  );
};

export default LoginPage;
