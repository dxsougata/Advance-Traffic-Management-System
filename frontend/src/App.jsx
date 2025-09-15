

import React, { useState } from 'react';
// FIXED: The paths now point to the files in the current folder.
import LoginPage from './LoginPage.jsx';
import HeroPage from './HeroPage.jsx';
import Dashboard from './Dashboard.jsx';


function App() {
  // We use a state to track which page we are on: 'login', 'hero', or 'dashboard'
  const [page, setPage] = useState('login');

  const handleGetStarted = () => {
    setPage('hero');
  };
  
  const handleLogin = () => {
    // For now, login also just goes to the hero page.
    // In a real app, you would validate credentials here.
    setPage('hero');
  };

  const handleStartDashboard = () => {
    setPage('dashboard');
  };

  // --- NEW: Function to handle going back ---
  const handleBack = () => {
    if (page === 'hero') {
      setPage('login'); // From hero, go back to login
    } else if (page === 'dashboard') {
      setPage('hero'); // From dashboard, go back to hero
    }
  };

  // Render the correct page based on the current state
  if (page === 'login') {
    return <LoginPage onGetStarted={handleGetStarted} onLogin={handleLogin} />;
  }
  
  if (page === 'hero') {
    // Pass the new handleBack function to the HeroPage
    return <HeroPage onStart={handleStartDashboard} onBack={handleBack} />;
  }

  if (page === 'dashboard') {
    // Pass the new handleBack function to the Dashboard
    return <Dashboard onBack={handleBack} />;
  }

  return null; // Should not happen
}

export default App;

