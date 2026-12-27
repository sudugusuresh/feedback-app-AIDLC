import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, beforeEach, expect, vi } from 'vitest';

// Vitest runs without global test functions, so React is told here that tests use act().
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

// No test may reach the network. A call that a test did not replace fails that test,
// even when the code under test turns the error into a normal result.
let unexpectedCalls = [];

beforeEach(() => {
  unexpectedCalls = [];
  vi.stubGlobal('fetch', (url) => {
    unexpectedCalls.push(String(url));
    throw new Error(`Unexpected network call to ${url}`);
  });
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  expect(unexpectedCalls).toEqual([]);
});
