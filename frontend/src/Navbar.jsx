
import React from 'react';

const Navbar = ({ onBack, showBackButton }) => {
  return (
    <nav className="flex justify-between items-center py-4 px-2 md:px-8">
      <h1 className="text-2xl font-bold">Smart Traffic AI</h1>
      <div className="hidden md:flex items-center gap-8 text-md font-light">
        {['Service', 'Our Work', 'About Us', 'Insights'].map((item) => (
          <a key={item} href="#" className="hover:text-green-400 transition-colors duration-300">{item}</a>
        ))}
      </div>
      
      {showBackButton ? (
        <button
          onClick={onBack}
          className="border-[1px] border-white rounded-full px-5 py-2 text-md font-light hover:bg-white hover:text-black transition-all duration-300"
        >
          Back
        </button>
      ) : (
        <a
          href="#"
          className="border-[1px] border-white rounded-full px-5 py-2 text-md font-light hover:bg-white hover:text-black transition-all duration-300"
        >
          Contact
        </a>
      )}
    </nav>
  );
};

export default Navbar;
