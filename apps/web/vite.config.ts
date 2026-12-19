import {defineConfig} from 'vite'

export default defineConfig({
  server:{host:'127.0.0.1',proxy:{'/api':'http://127.0.0.1:8765'}},
  build:{
    rollupOptions:{
      output:{manualChunks:{
        canvas:['@xyflow/react'],
        icons:['lucide-react'],
      }},
    },
  },
})
