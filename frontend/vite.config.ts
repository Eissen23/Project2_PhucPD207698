import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const BACKEND_URL = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/auth': { target: BACKEND_URL, changeOrigin: true },
      '/token': { target: BACKEND_URL, changeOrigin: true },
      '/teacher_subjects': { target: BACKEND_URL, changeOrigin: true },
      '/meetings': { target: BACKEND_URL, changeOrigin: true },
      '/groups': { target: BACKEND_URL, changeOrigin: true },
      '/api': { target: BACKEND_URL, changeOrigin: true },
    },
  },
})
