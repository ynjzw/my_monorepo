import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue' // 1. 引入插件
import { resolve } from 'path'
import { readFileSync } from 'fs'

export default defineConfig({
  plugins: [
    vue({
      reactivityTransform: true
    }) ,// 2. 将插件添加到数组中
    {
      name: 'serve-onnx-mjs',
      configureServer(server) {
        server.middlewares.use((req, res, next) => {
          // 提取不含查询参数的路径
          const pathname = req.url?.split('?')[0]
          if (!pathname?.startsWith('/onnx/') || !pathname.endsWith('.mjs')) {
            return next()
          }

          const filePath = resolve(__dirname, 'public', pathname.slice(1))
          try {
            const content = readFileSync(filePath)
            res.setHeader('Content-Type', 'text/javascript')
            res.end(content)
          } catch (err) {
            next(err)
          }
        })
      }
    }
  ],
  resolve: {
    alias: {
      '@': resolve(__dirname, './src'),
      '@components': './src/components'
    }
  },
  server:{
    host:'0.0.0.0',
    port:5173,
    proxy:{
      '/api':{
        target:'http://127.0.0.1:8000',
        changeOrigin:true,
        rewrite:(path)=> path.replace(/^\/api/,'')
      }
    },
    headers: {
      'Cross-Origin-Opener-Policy': 'same-origin',
      'Cross-Origin-Embedder-Policy': 'require-corp',
    },
  },
})