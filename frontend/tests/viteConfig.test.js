// @vitest-environment node
import { describe, expect, it, vi } from 'vitest';
import packageJson from '../package.json';
import viteConfig from '../vite.config.js';

const commands = [
  ['dev', { command: 'serve', mode: 'development', isPreview: false }],
  ['build', { command: 'build', mode: 'production', isPreview: false }],
  ['preview', { command: 'serve', mode: 'production', isPreview: true }],
];

describe('the Vite configuration', () => {
  it.each(['server', 'preview'])('serves %s only at http://localhost:3000', (section) => {
    const config = viteConfig(commands[0][1]);

    expect(config[section]).toEqual({ host: 'localhost', port: 3000, strictPort: true });
  });

  it.each(commands)('checks both base URLs for %s', (_name, environment) => {
    vi.stubEnv('VITE_SUBMISSION_API_URL', 'http://127.0.0.1:8000/');
    expect(() => viteConfig(environment)).toThrow('VITE_SUBMISSION_API_URL');

    vi.stubEnv('VITE_SUBMISSION_API_URL', 'http://127.0.0.1:8000');
    vi.stubEnv('VITE_ANALYTICS_API_URL', '');
    expect(() => viteConfig(environment)).toThrow('VITE_ANALYTICS_API_URL');
  });

  it('is not overridden by any npm script', () => {
    const scripts = Object.values(packageJson.scripts);

    expect(scripts).toContain('vite');
    expect(scripts).toContain('vite preview');
    for (const script of scripts) {
      expect(script).not.toMatch(/--(host|port|config)\b|(^|\s)-c\b/);
    }
  });
});
