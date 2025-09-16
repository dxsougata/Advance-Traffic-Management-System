import React, { useState } from 'react';

const LoginPage = ({ onGetStarted, onLogin, onSignUp }) => {
  // ... (state and functions remain the same)
  const [isLoginView, setIsLoginView] = useState(true);
  const [name, setName] = useState('');
  const [userId, setUserId] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [isLoading, setIsLoading] = useState(false);

  const toggleView = () => {
    setIsLoginView(!isLoginView);
    setName('');
    setUserId('');
    setPassword('');
    setConfirmPassword('');
    setErrors({});
  };

  const validateForm = () => {
    const newErrors = {};
    if (!isLoginView && !name) newErrors.name = 'Full name is required.';
    if (!userId) newErrors.userId = 'User ID is required.';
    if (!password) newErrors.password = 'Password is required.';
    if (!isLoginView) {
      if (!confirmPassword) {
        newErrors.confirmPassword = 'Please confirm your password.';
      } else if (password !== confirmPassword) {
        newErrors.confirmPassword = 'Passwords do not match.';
      }
    }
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
    <div className="min-h-screen text-white font-sans flex items-center justify-center p-4">
      {/* FIXED: Changed bg-green-900/40 to bg-gray-900/40 for a darker, more subtle glow */}
      <div className="absolute top-1/2 left-1/2 w-[80vw] h-[80vh] bg-gray-900/40 rounded-full -translate-x-1/2 -translate-y-1/2 blur-3xl opacity-50"></div> 
      
      <div className="container mx-auto grid grid-cols-1 md:grid-cols-2 gap-16 items-center z-10">
        
        {/* Left Side: Title and Get Started Button */}
        <div className="text-center md:text-left animate-fade-in-left">
          <h2 className="text-lg text-green-300 uppercase tracking-widest">Smart Traffic</h2>
          <h1 className="text-5xl md:text-7xl font-extrabold my-3 leading-tight">
            Management System
          </h1>
          {/* <button 
            onClick={onGetStarted}
            className="mt-6 bg-slate-100 text-black font-bold py-3 px-8 rounded-full text-lg hover:bg-green-400 transition-all duration-300 transform hover:scale-105"
          >
            Get Started
          </button> */}
        </div>

        {/* Right Side: Login / Sign Up Form */}
        <div className="bg-white/10 backdrop-blur-md p-8 rounded-2xl shadow-2xl border border-white/20 animate-fade-in-right">
          <h3 className="text-3xl font-bold mb-6 text-center text-green-300">
            {isLoginView ? 'Login' : 'Create Account'}
          </h3>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {!isLoginView && (
              <div>
                <label htmlFor="name" className="block text-sm font-medium text-slate-300">Full Name</label>
                <input type="text" id="name" value={name} onChange={(e) => setName(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 focus:ring-green-500 ${errors.name ? 'border-red-500' : 'border-slate-600'}`} required />
                {errors.name && <p className="text-red-400 text-sm mt-1">{errors.name}</p>}
              </div>
            )}
            <div>
              <label htmlFor="userid" className="block text-sm font-medium text-slate-300">User ID</label>
              <input type="text" id="userid" value={userId} onChange={(e) => setUserId(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 focus:ring-green-500 ${errors.userId ? 'border-red-500' : 'border-slate-600'}`} required />
              {errors.userId && <p className="text-red-400 text-sm mt-1">{errors.userId}</p>}
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-300">Password</label>
              <input type="password" id="password" value={password} onChange={(e) => setPassword(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 focus:ring-green-500 ${errors.password ? 'border-red-500' : 'border-slate-600'}`} required />
              {errors.password && <p className="text-red-400 text-sm mt-1">{errors.password}</p>}
            </div>
            {!isLoginView && (
              <div>
                <label htmlFor="confirmPassword" className="block text-sm font-medium text-slate-300">Confirm Password</label>
                <input type="password" id="confirmPassword" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 focus:ring-green-500 ${errors.confirmPassword ? 'border-red-500' : 'border-slate-600'}`} required />
                {errors.confirmPassword && <p className="text-red-400 text-sm mt-1">{errors.confirmPassword}</p>}
              </div>
            )}
            <button type="submit" disabled={isLoading} className="w-full bg-green-600 hover:bg-green-700 text-white font-bold py-3 px-4 rounded-lg text-lg transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed mt-4">
              {isLoading ? 'Processing...' : (isLoginView ? 'Login' : 'Sign Up')}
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