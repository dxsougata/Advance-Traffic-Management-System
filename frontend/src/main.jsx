import React from 'react'
import ReactDOM from 'react-dom/client'
// This path './App.jsx' means 'App.jsx' must be in the same folder as this file.
import App from './App.jsx'
// This path './index.css' means 'index.css' must be in the same folder as this file.
import './index.css' 

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)

