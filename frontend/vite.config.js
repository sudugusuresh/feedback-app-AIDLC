import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';
import { checkBaseUrls } from './config/checkBaseUrls.js';

const frontendFolder = fileURLToPath(new URL('.', import.meta.url));

// The APIs allow only http://localhost:3000, and no other device may open the UI.
const address = { host: 'localhost', port: 3000, strictPort: true };

// Vite calls this function for dev, build and preview, so the settings are always checked.
export default defineConfig(({ mode }) => {
  checkBaseUrls(loadEnv(mode, frontendFolder, 'VITE_'));

  return {
    plugins: [react()],
    server: address,
    preview: address,
  };
});
