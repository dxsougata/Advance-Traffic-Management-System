import React, { useState } from 'react';
import LoginPage from './LoginPage.jsx';
import HeroPage from './HeroPage.jsx';
import Dashboard from './Dashboard.jsx';
import Squares from './Squares.jsx';

function App() {
  const [page, setPage] = useState('login');
  const handleGetStarted = () => setPage('hero');
  const handleLogin = () => setPage('hero');
  const handleStartDashboard = () => setPage('dashboard');
  const handleBack = () => {
    if (page === 'hero') setPage('login');
    else if (page === 'dashboard') setPage('hero');
  };

  const renderPage = () => {
    if (page === 'login') {
      return <LoginPage onGetStarted={handleGetStarted} onLogin={handleLogin} />;
    }
    if (page === 'hero') {
      return <HeroPage onStart={handleStartDashboard} onBack={handleBack} />;
    }
    if (page === 'dashboard') {
      return <Dashboard onBack={handleBack} />;
    }
    return null;
  };

  return (
    // FIXED: Changed bg-[#0d1a0f] to bg-black
    <div className="relative w-full min-h-screen bg-black"> 
      <Squares 
        speed={0.5} 
        squareSize={30}
        direction='diagonal'
        // Keeping a subtle green for the grid lines
        borderColor='rgba(134, 239, 172, 0.2)' 
        hoverFillColor='rgba(134, 239, 172, 0.5)'
      />
      <div className="relative z-10 w-full h-full">
        {renderPage()}
      </div>
    </div>
  );
}

export default App;