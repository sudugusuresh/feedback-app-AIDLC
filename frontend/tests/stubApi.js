import { act } from '@testing-library/react';
import { expect, onTestFinished, vi } from 'vitest';

const ROUTES = [
  'POST http://submission.test:8000/api/feedback',
  'GET http://analytics.test:8001/api/analytics/overall',
  'GET http://analytics.test:8001/api/analytics/products',
  'GET http://analytics.test:8001/api/analytics/feedback?filter=recent',
  'GET http://analytics.test:8001/api/analytics/feedback?filter=high',
  'GET http://analytics.test:8001/api/analytics/feedback?filter=low',
];

/** Lets React and ApiClient finish what an answer set in motion. */
async function settle(release) {
  await act(async () => {
    release();
    for (let turn = 0; turn < 10; turn += 1) await Promise.resolve();
  });
}

/**
 * Replaces fetch for the page tests and holds every answer back until the test releases it, in
 * the order the test chooses. It does not react to an aborted request, so ApiClient has to stop
 * waiting by itself. A call to any other address fails the test.
 */
export default function stubApi() {
  const calls = [];
  const unexpectedCalls = [];
  onTestFinished(() => expect(unexpectedCalls).toEqual([]));

  vi.stubGlobal('fetch', (url, options) => {
    const route = `${options.method} ${url}`;
    if (!ROUTES.includes(route)) unexpectedCalls.push(route);

    return new Promise((resolve, reject) => {
      calls.push({
        path: url.replace(/^.*\/api\//, ''),
        body: options.body && JSON.parse(options.body),
        signal: options.signal,
        answer: (status, body) =>
          settle(() => resolve({ status, json: async () => JSON.parse(JSON.stringify(body)) })),
        fail: () => settle(() => reject(new TypeError('Failed to fetch'))),
      });
    });
  });

  return {
    calls,
    paths: () => calls.map((call) => call.path),
    /** The latest call whose path starts with the given text. */
    latest: (path) => calls.findLast((call) => call.path.startsWith(path)),
  };
}
