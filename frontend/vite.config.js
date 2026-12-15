import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // The browser only ever talks to one origin, so the login cookie just works.
    proxy: { '/api': process.env.API_URL ?? 'http://localhost:8000' },
    // File change events do not always reach a container, so check the files instead.
    watch: { usePolling: process.env.WATCH_POLLING === 'true', interval: 300 },
  },
})
