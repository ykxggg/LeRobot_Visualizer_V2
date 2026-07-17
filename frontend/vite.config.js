const { defineConfig } = require('vite')
const vue = require('@vitejs/plugin-vue2').default
const path = require('path')

// https://vitejs.dev/config/
module.exports = defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src')
    }
  },
  server: {
    port: 3000,
    open: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:7861',
        changeOrigin: true
      }
    }
  }
})
