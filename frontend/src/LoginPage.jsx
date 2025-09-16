

import React, { useState } from 'react';

const LoginPage = ({ onLogin, onSignUp }) => {
  const [isLoginView, setIsLoginView] = useState(true);
  const [name, setName] = useState('');
  const [userId, setUserId] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [isLoading, setIsLoading] = useState(false);

  const toggleView = () => {
    setIsLoginView(!isLoginView);
    setName(''); setUserId(''); setPassword(''); setConfirmPassword(''); setErrors({});
  };

  const validateForm = () => {
    const newErrors = {};
    if (!isLoginView && !name) newErrors.name = 'Full name is required.';
    if (!userId) newErrors.userId = 'User ID is required.';
    if (!password) newErrors.password = 'Password is required.';
    if (!isLoginView && password !== confirmPassword) newErrors.confirmPassword = 'Passwords do not match.';
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!validateForm()) return;
    setIsLoading(true);
    if (isLoginView) {
      setTimeout(() => { onLogin({ userId, password }); setIsLoading(false); }, 1000);
    } else {
      setTimeout(() => { onSignUp({ name, userId, password }); setIsLoading(false); }, 1000);
    }
  };

  return (
    <div className="min-h-screen text-white font-sans flex items-center justify-center p-15">
      <div className="container mx-auto grid grid-cols-1 md:grid-cols-2 gap-16 items-center">
        <div className="text-center md:text-left">
          <h2 className="text-lg text-green-300 uppercase tracking-widest">Smart Traffic</h2>
          {/* FIXED: Reverted back to a standard h1 tag */}
          <h1 className="text-5xl md:text-7xl font-extrabold my-3 leading-tight">
            Management System
          </h1>
        </div>
        
        <div className="bg-gray-700/50 backdrop-blur-sm p-8 rounded-2xl shadow-lg border border-gray-600/50">
          <h3 className="text-3xl font-bold mb-6 text-center text-green-400">
            {isLoginView ? 'Login' : 'Create Account'}
          </h3>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {!isLoginView && (
              <div>
                <label htmlFor="name" className="block text-sm font-medium text-slate-300">Full Name</label>
                <input type="text" id="name" value={name} onChange={(e) => setName(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2  ${errors.name ? 'border-red-500' : 'border-slate-600'}`} required />
              </div>
            )}
            <div>
              <label htmlFor="userid" className="block text-sm font-medium text-slate-300">User ID</label>
              <input type="text" id="userid" value={userId} onChange={(e) => setUserId(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2  ${errors.userId ? 'border-red-500' : 'border-slate-600'}`} required />
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-300">Password</label>
              <input type="password" id="password" value={password} onChange={(e) => setPassword(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2  ${errors.password ? 'border-red-500' : 'border-slate-600'}`} required />
            </div>
            {!isLoginView && (
              <div>
                <label htmlFor="confirmPassword" className="block text-sm font-medium text-slate-300">Confirm Password</label>
                <input type="password" id="confirmPassword" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2  ${errors.confirmPassword ? 'border-red-500' : 'border-slate-600'}`} required />
              </div>
            )}
            <button type="submit" disabled={isLoading} className="w-full bg-black hover:bg-gradient-to-bl text-white font-bold py-3 px-4 rounded-lg text-lg transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed mt-4">
              {isLoginView ? 'Login' : 'Sign Up'}
            </button>
          </form>
          <p className="text-center text-slate-400 mt-6 text-sm">
            {isLoginView ? "Don't have an account?" : "Already have an account?"}
            <button onClick={toggleView} className="font-semibold text-green-400 hover:text-green-300 ml-2 focus:outline-none">
              {isLoginView ? 'Sign Up' : 'Login'}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;