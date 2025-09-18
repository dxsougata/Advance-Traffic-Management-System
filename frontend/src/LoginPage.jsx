import React, { useState } from 'react';

// Use a relative API base so Vite dev server can proxy to backend
const API_BASE_URL = '/api';

const LoginPage = ({ onLogin }) => { // We only need onLogin to pass the token up
  const [isLoginView, setIsLoginView] = useState(true);
  const [name, setName] = useState('');
  const [userId, setUserId] = useState(''); // This corresponds to 'email_id' in your backend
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
    if (!isLoginView && !name.trim()) newErrors.name = 'Full name is required.';
    if (!userId.trim()) newErrors.userId = 'User ID (Email) is required.';
    // Basic email validation
    else if (!/\S+@\S+\.\S+/.test(userId)) newErrors.userId = 'Email address is invalid.';

    if (!password) newErrors.password = 'Password is required.';
    else if (password.length < 6) newErrors.password = 'Password must be at least 6 characters.';

    if (!isLoginView && password !== confirmPassword) {
      newErrors.confirmPassword = 'Passwords do not match.';
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validateForm()) return;
    
    setIsLoading(true);
    setErrors({}); // Clear previous errors

    try {
  // backend routes: POST /api/users (signup) and POST /api/users/login (login)
  let endpoint = isLoginView ? '/users/login' : '/users';
      let body = isLoginView 
        ? { email_id: userId, password }
        : { name, email_id: userId, password };

      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        // include credentials so httpOnly cookies from backend are stored
        credentials: 'include',
        body: JSON.stringify(body),
      });

      const data = await response.json();

      if (!response.ok) {
        // If the server returns an error, display it
        throw new Error(data.message || 'An unknown error occurred.');
      }
      
      if (isLoginView) {
        // For login, call /api/users/me to get the current user object (backend attaches cookie)
        try {
          const meResp = await fetch(`${API_BASE_URL}/users/me`, { credentials: 'include' });
          const meData = await meResp.json();
          if (!meResp.ok) throw new Error(meData.message || 'Failed to fetch user');
          onLogin(meData.user);
        } catch (err) {
          setErrors({ form: err.message });
        }
      } else {
        // For sign-up, switch to the login view so they can log in
        console.log('Sign-up successful:', data);
        alert('Account created successfully! Please log in.');
        toggleView(); // Switch to login form
      }

    } catch (error) {
      // Catch any network errors or errors thrown from the response check
      setErrors({ form: error.message });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen text-white font-sans flex items-center justify-center p-4">
      <div className="container mx-auto grid grid-cols-1 md:grid-cols-2 gap-16 items-center">
        <div className="text-center md:text-left">
          <h2 className="text-lg text-green-300 uppercase tracking-widest">Smart Traffic</h2>
          <h1 className="text-5xl md:text-7xl font-extrabold my-3 leading-tight">
            Management System
          </h1>
        </div>
        
        <div className="bg-gray-700/50 backdrop-blur-sm p-8 rounded-2xl shadow-lg border border-gray-600/50">
          <h3 className="text-3xl font-bold mb-6 text-center text-green-400">
            {isLoginView ? 'Login' : 'Create Account'}
          </h3>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {/* Display general form errors here */}
            {errors.form && <p className="text-red-500 text-center text-sm">{errors.form}</p>}

            {!isLoginView && (
              <div>
                <label htmlFor="name" className="block text-sm font-medium text-slate-300">Full Name</label>
                <input type="text" id="name" value={name} onChange={(e) => setName(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 ${errors.name ? 'border-red-500' : 'border-slate-600'}`} required />
                {errors.name && <p className="text-red-500 text-xs mt-1">{errors.name}</p>}
              </div>
            )}
            <div>
              <label htmlFor="userid" className="block text-sm font-medium text-slate-300">User ID (Email)</label>
              <input type="email" id="userid" value={userId} onChange={(e) => setUserId(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 ${errors.userId ? 'border-red-500' : 'border-slate-600'}`} required />
              {errors.userId && <p className="text-red-500 text-xs mt-1">{errors.userId}</p>}
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-300">Password</label>
              <input type="password" id="password" value={password} onChange={(e) => setPassword(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 ${errors.password ? 'border-red-500' : 'border-slate-600'}`} required />
              {errors.password && <p className="text-red-500 text-xs mt-1">{errors.password}</p>}
            </div>
            {!isLoginView && (
              <div>
                <label htmlFor="confirmPassword" className="block text-sm font-medium text-slate-300">Confirm Password</label>
                <input type="password" id="confirmPassword" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className={`mt-1 block w-full bg-black/30 border rounded-lg shadow-sm py-3 px-4 focus:outline-none focus:ring-2 ${errors.confirmPassword ? 'border-red-500' : 'border-slate-600'}`} required />
                {errors.confirmPassword && <p className="text-red-500 text-xs mt-1">{errors.confirmPassword}</p>}
              </div>
            )}
            <button type="submit" disabled={isLoading} className="w-full bg-black hover:bg-gradient-to-bl text-white font-bold py-3 px-4 rounded-lg text-lg transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed mt-4">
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