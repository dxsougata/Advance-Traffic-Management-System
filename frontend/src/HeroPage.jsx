
import React from 'react';
import Navbar from './Navbar.jsx';
import Footer from './Footer.jsx';

// The 'onStart' and 'onBack' props are passed in from App.jsx
const HeroPage = ({ onStart, onBack }) => {
  return (
    <div className="bg-[#111111] min-h-screen font-['Founders_Grotesk'] text-white p-5 flex flex-col">
      {/* We pass the onBack function to the Navbar */}
      <Navbar onBack={onBack} showBackButton={true} />

      <main className="flex-grow flex flex-col justify-center items-start px-2 md:px-8">
        <div className="text-6xl md:text-8xl font-bold uppercase leading-none tracking-tighter">
          <h2
            className="animate-slide-up opacity-0"
            style={{ animationFillMode: 'forwards', animationDelay: '0.2s' }}
          >
            Smart Traffic
          </h2>
          <div className="flex items-center">
            <div
              className="w-[12vw] h-[7vw] bg-green-500 rounded-md mr-4 animate-slide-up opacity-0"
              style={{ animationFillMode: 'forwards', animationDelay: '0.4s' }}
            ></div>
            <h2
              className="animate-slide-up opacity-0"
              style={{ animationFillMode: 'forwards', animationDelay: '0.6s' }}
            >
              Management
            </h2>
          </div>
          <h2
            className="animate-slide-up opacity-0"
            style={{ animationFillMode: 'forwards', animationDelay: '0.8s' }}
          >
            System
          </h2>
        </div>
      </main>

      {/* We pass the onStart function to the Footer */}
      <Footer onStart={onStart} />
    </div>
  );
};

export default HeroPage;
