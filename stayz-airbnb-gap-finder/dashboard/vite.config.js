import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Static SPA, deployable to Vercel/Netlify.
export default defineConfig({
  plugins: [react()],
  base: './',
})
