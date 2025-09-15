
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite' // Yeh nayi line add hui hai

// https://vite.dev/config/
export default defineConfig({
  // Yahan hum 'tailwindcss()' ko add kar rahe hain
  plugins: [react(), tailwindcss()],
})