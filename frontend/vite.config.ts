import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const target = env.VITE_API_TARGET || 'http://127.0.0.1:8000'
  const proxy = Object.fromEntries(
    ['/auth', '/products', '/orders', '/users', '/dashboard', '/health'].map(path => [path, { target }]),
  )
  return {
    plugins: [react(), tailwindcss()],
    server: { host: '127.0.0.1', proxy },
  }
})
