import { describe, expect, it } from 'vitest';
import { BASE_URL_SETTINGS, checkBaseUrls } from '../config/checkBaseUrls.js';

const validSettings = {
  VITE_SUBMISSION_API_URL: 'http://127.0.0.1:8000',
  VITE_ANALYTICS_API_URL: 'http://127.0.0.1:8001',
};

const checkWith = (name, value) => () => checkBaseUrls({ ...validSettings, [name]: value });

describe('checkBaseUrls', () => {
  it.each([
    'http://127.0.0.1:8000',
    'https://localhost',
    'http://[::1]:8000',
    'https://api.example.com:443',
  ])('accepts %s', (value) => {
    expect(checkWith('VITE_SUBMISSION_API_URL', value), 'as the submission address').not.toThrow();
    expect(checkWith('VITE_ANALYTICS_API_URL', value), 'as the analytics address').not.toThrow();
  });

  it.each([
    ['a missing value', undefined, 'is missing'],
    ['an empty value', '', 'is missing'],
    ['a trailing slash', 'http://127.0.0.1:8000/', 'is not a valid base URL'],
    ['a path', 'http://127.0.0.1:8000/api', 'is not a valid base URL'],
    ['a query', 'http://127.0.0.1:8000?a=1', 'is not a valid base URL'],
    ['a fragment', 'http://127.0.0.1:8000#top', 'is not a valid base URL'],
    ['a user name', 'http://someone@127.0.0.1:8000', 'is not a valid base URL'],
    ['another scheme', 'ftp://127.0.0.1:8000', 'is not a valid base URL'],
    ['no scheme', '127.0.0.1:8000', 'is not a valid base URL'],
    ['a port that cannot exist', 'http://127.0.0.1:99999', 'is not a valid base URL'],
  ])('refuses %s and names the setting', (_case, value, problem) => {
    for (const name of BASE_URL_SETTINGS) {
      expect(checkWith(name, value)).toThrow(`${name} ${problem}`);
    }
  });
});
