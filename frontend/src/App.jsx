import React, { useState } from 'react';
import LoginPage from './LoginPage.jsx';
// REMOVED: No longer need to import HeroPage
// import HeroPage from './HeroPage.jsx'; 
import Dashboard from './Dashboard.jsx';
import Squares from './Squares.jsx';

function App() {
  const [page, setPage] = useState('login');

  // FIXED: onLogin now goes directly to 'dashboard'
  const handleLogin = () => {
    // In a real app, you would validate credentials here first
    setPage('dashboard');
  };

  // REMOVED: The handleGetStarted function is no longer needed
  // const handleGetStarted = () => setPage('hero');

  // FIXED: onSignUp can also go directly to the dashboard after registration
  const handleSignUp = () => {
    setPage('dashboard');
  };

  // FIXED: The back button on the dashboard now goes back to 'login'
  const handleBack = () => {
    if (page === 'dashboard') {
      setPage('login');
    }
  };

  // This function conditionally renders the correct page
  const renderPage = () => {
    if (page === 'login') {
      // Pass the updated onLogin and a new onSignUp handler to LoginPage
      // The onGetStarted prop is no longer needed
      return <LoginPage onLogin={handleLogin} onSignUp={handleSignUp} />;
    }
    // REMOVED: The logic for rendering HeroPage is gone
    if (page === 'dashboard') {
      return <Dashboard onBack={handleBack} />;
    }
    return null;
  };

  return (
    <div className="relative w-full min-h-screen bg-black">
      <Squares 
        speed={0.5} 
        squareSize={30}
        direction='diagonal'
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