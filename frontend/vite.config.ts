import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, type ProxyOptions } from 'vite'
import vue from '@vitejs/plugin-vue'

const BACKEND_URL = 'http://127.0.0.1:8000'

function apiProxy(): ProxyOptions {
  return {
    target: BACKEND_URL,
    changeOrigin: true,
    bypass(req) {
      // Browser navigation / page refreshes send Accept: text/html.
      // Serve the Vue SPA instead of proxying to DRF's HTML browsable API.
      if (req.headers.accept?.includes('text/html')) {
        return '/index.html'
      }
    },
  }
}

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/auth': apiProxy(),
      '/token': apiProxy(),
      '/teacher_subjects': apiProxy(),
      '/meetings': apiProxy(),
      '/groups': apiProxy(),
      '/api': apiProxy(),
    },
  },
})
