import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Dónde está la API. Dentro de Docker es el servicio "api"; fuera, tu localhost.
const apiUrl = process.env.API_URL ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // escucha en 0.0.0.0 para que se vea desde fuera del contenedor
    port: 5173,
    // El navegador solo habla con Vite (mismo origen). Todo lo que empiece por
    // /api, Vite se lo reenvía a FastAPI quitándole el prefijo:
    //   navegador → /api/health → Vite → http://api:8000/health
    // Así no hace falta CORS.
    proxy: {
      '/api': {
        target: apiUrl,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
