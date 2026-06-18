// vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, './src') } },
  server: {
    port: 3000,
    proxy: {
      '/api': { target: 'http://localhost:5000', changeOrigin: true },
    },
  },
  build: {
    outDir:    'dist',
    sourcemap: false,
    // Code splitting — each lazy-loaded page becomes its own chunk
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/react'))       return 'react-vendor'
          if (id.includes('node_modules/recharts'))    return 'charts'
          if (id.includes('node_modules/react-router')) return 'router'
          if (id.includes('node_modules/axios'))       return 'http'
        },
      },
    },
  },
  test: {
    globals:     true,
    environment: 'jsdom',
    setupFiles:  ['./src/tests/setup.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html', 'lcov'],
      exclude:  ['node_modules/', 'src/tests/', '*.config.*'],
    },
  },
})
