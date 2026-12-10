// Runs the real Dashboard with shots/mock-transport.js in place of src/data/transport.js, for report screenshots.
//   npx vite --config shots/vite.config.js      then open  http://localhost:5199/?scene=alert
// Installable build:  npx vite build --config shots/vite.config.js && npx vite preview --config shots/vite.config.js  (port 5198)
// On the emulator run  adb reverse tcp:5198 tcp:5198  and open http://localhost:5198 (localhost counts as secure, so it installs).
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const mock = fileURLToPath(new URL('./mock-transport.js', import.meta.url));

export default defineConfig({
  root: fileURLToPath(new URL('..', import.meta.url)),
  plugins: [
    {
      name: 'aquanode-mock-transport',
      enforce: 'pre',
      resolveId(source) {
        if (/(^|\/)data\/transport\.js$/.test(source)) return mock;
      },
    },
    react(),
  ],
  server: { port: 5199, strictPort: true, host: '127.0.0.1' },
  // The production build registers the service worker, so Chrome offers "Install app" (Home Screen, no URL bar).
  build: { outDir: 'shots/dist', emptyOutDir: true },
  preview: { port: 5198, strictPort: true, host: '127.0.0.1' },
});
