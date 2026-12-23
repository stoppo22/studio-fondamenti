import { defineConfig, type ProxyOptions } from 'vite'

// In sviluppo: `uv run simulatore --no-browser`, poi `npm run dev` e http://127.0.0.1:5173/_entra
// (/_entra porta il cookie del server: i cookie valgono per tutte le porte dello stesso host).
const server = process.env.SIMULATORE_URL ?? 'http://127.0.0.1:8765'
const miei = ['http://127.0.0.1:5173', 'http://localhost:5173']

// L'Origin si riscrive solo se è quello di Vite: gli altri passano così come sono e il server li rifiuta.
const origine = (richiesta: { setHeader(n: string, v: string): void }, req: { headers: { origin?: string } }) => {
  if (req.headers.origin && miei.includes(req.headers.origin)) richiesta.setHeader('origin', server)
}
const proxy: ProxyOptions = {
  target: server,
  changeOrigin: true,
  ws: true,
  configure: (p) => {
    p.on('proxyReq', origine)
    p.on('proxyReqWs', origine)
  },
}

export default defineConfig({
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    cors: false,
    proxy: { '/api': proxy, '/_entra': { ...proxy, ws: false, rewrite: () => '/' } },
  },
  // dentro il pacchetto Python: chi installa l'app non deve avere Node
  build: { outDir: '../simulatore/pagina', emptyOutDir: true, chunkSizeWarningLimit: 5000 },
})
