import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// Some Windows terminals open in "d:\..." while Vite always uses "D:\...". Vitest 5.1.2 then
// loads itself twice, and every test file fails with "Vitest failed to find the runner".
// Starting its workers from the upper-case path avoids that. Nothing changes elsewhere.
const upperCaseDriveLetter = {
  name: 'upper-case-drive-letter',
  configureVitest({ vitest }) {
    vitest.distPath = vitest.distPath.replace(/^[a-z]:/, (drive) => drive.toUpperCase());
  },
};

// Kept apart from vite.config.js, so the tests need no frontend/.env.
export default defineConfig({
  plugins: [react(), upperCaseDriveLetter],
  test: {
    environment: 'jsdom',
    include: ['tests/**/*.test.{js,jsx}'],
    setupFiles: ['tests/setup.js'],
    // Loading ESLint for the lint rule tests can take longer than the default 5 seconds.
    testTimeout: 30_000,
    restoreMocks: true,
    unstubEnvs: true,
    unstubGlobals: true,
    env: {
      VITE_SUBMISSION_API_URL: 'http://submission.test:8000',
      VITE_ANALYTICS_API_URL: 'http://analytics.test:8001',
      TZ: 'Asia/Kolkata',
    },
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{js,jsx}', 'config/**/*.js'],
      reporter: ['text', 'html'],
    },
  },
});
