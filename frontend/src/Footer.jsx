
import React from 'react';

const Footer = ({ onStart }) => {
  return (
    <footer className="flex flex-col md:flex-row justify-end items-center py-4 px-2 md:px-8 border-t-[1px] border-zinc-700">
      <div className="flex items-center gap-2">
        <button onClick={onStart} className="group flex items-center justify-center gap-3 px-8 py-4 bg-transparent border-[1px] border-zinc-500 rounded-full hover:bg-sky-500 hover:border-sky-500 transition-all duration-300">
          <span className="text-lg uppercase">Start</span>
          <div className="transform transition-transform duration-300 group-hover:rotate-45">
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16">
              <path d="M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0zM4.5 7.5a.5.5 0 0 0 0 1h5.793l-2.147 2.146a.5.5 0 0 0 .708.708l3-3a.5.5 0 0 0 0-.708l-3-3a.5.5 0 1 0-.708.708L10.293 7.5H4.5z"/>
            </svg>
          </div>
        </button>
      </div>
    </footer>
  );
};

export default Footer;
