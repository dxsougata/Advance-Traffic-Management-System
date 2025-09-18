


import React, { useState } from 'react';
import LoginPage from './LoginPage.jsx';
import Dashboard from './Dashboard.jsx';
import Squares from './Squares.jsx';
import './App.css'; // Make sure to import the CSS file

function App() {
  const [page, setPage] = useState('login');
  const [user, setUser] = useState(null);

  const handleLogin = (userObj) => {
    setUser(userObj);
    setPage('dashboard');
  };
  const handleSignUp = (userObj) => {
    setUser(userObj);
    setPage('dashboard');
  };
  const handleBack = () => {
    if (page === 'dashboard') {
      setPage('login');
    }
  };

  const renderPage = () => {
    if (page === 'login') {
      return <LoginPage onLogin={handleLogin} onSignUp={handleSignUp} />;
    }
    if (page === 'dashboard') {
      return <Dashboard onBack={handleBack} user={user} />;
    }
    return null;
  };

  return (
    <div className="app-container bg-black">
      <Squares 
        speed={0.5} 
        squareSize={40}
        direction='diagonal'
        borderColor='rgba(134, 239, 172, 0.1)'  // Very subtle green grid
        hoverFillColor='rgba(134, 239, 172, 0.2)' // Faint green glow on hover
      />
      
      {/* FIXED: Applied the .page-content class from your CSS file */}
      <div className="page-content">
        {renderPage()}
      </div>
    </div>
  );
}

export default App;