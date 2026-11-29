import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  let apiOrigin = "'self'";
  if (env.VITE_API_URL) {
    try { apiOrigin = new URL(env.VITE_API_URL).origin; }
    catch { throw new Error('VITE_API_URL must be an absolute HTTP(S) URL.'); }
    if (!/^https?:\/\//.test(apiOrigin)) throw new Error('VITE_API_URL must use HTTP or HTTPS.');
  }
  return {
    plugins: [react(), { name: 'api-origin-csp', transformIndexHtml(html: string) { return html.replace('__API_ORIGIN__', apiOrigin); } }],
    server: {
      port: 5173,
      proxy: env.VITE_API_URL ? undefined : {
        '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
        '/health': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      },
    },
  };
});
