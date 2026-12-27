import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  getFeedbackList,
  getOverallRating,
  getProductRatings,
  submitFeedback,
} from '../src/api/apiClient.js';

// The answers are written by hand from contract-summary.md (C1, C2 and C5).
const feedback = {
  product: 'Phone X',
  email: 'ravi@example.com',
  comment: 'Great battery',
  rating: 4,
};
const overall = { average_rating: '4.0', total_count: 12 };
const productRating = {
  product_key: 'phone x',
  display_name: 'Phone X',
  feedback_count: 12,
  average_rating: '4.0',
};
const listItem = {
  id: 7,
  product: 'Phone X',
  rating: 4,
  comment: 'Great battery',
  created_at: '2026-12-24T07:15:56.123456Z',
};

const jsonAnswer = (status, body) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
const textAnswer = (status, text) => new Response(text, { status });
const never = () => new Promise(() => {});

function stubFetch(answer) {
  const fetchStub = vi.fn(async () => answer());
  vi.stubGlobal('fetch', fetchStub);
  return fetchStub;
}

/** Tells whether a promise has settled, without waiting for it. */
function watch(promise) {
  const watched = { result: undefined };
  promise.then((result) => {
    watched.result = result;
  });
  return watched;
}

describe('submitFeedback', () => {
  it('sends one POST with the four values, JSON, and no credentials', async () => {
    const fetchStub = stubFetch(() => jsonAnswer(201, { message: 'Feedback submitted' }));

    await submitFeedback({ ...feedback, note: 'not part of the contract' });

    expect(fetchStub).toHaveBeenCalledTimes(1);
    const [url, options] = fetchStub.mock.calls[0];
    expect(url).toBe('http://submission.test:8000/api/feedback');
    expect(options.method).toBe('POST');
    expect(options.headers).toEqual({ 'Content-Type': 'application/json' });
    expect(options.credentials).toBe('omit');
    expect(JSON.parse(options.body)).toEqual(feedback);
  });

  it('is a success on 201 with an empty body', async () => {
    stubFetch(() => new Response(null, { status: 201 }));

    expect(await submitFeedback(feedback)).toEqual({ kind: 'success' });
  });

  it.each([500, 503])('could not submit on %s, without reading its HTML body', async (status) => {
    const answer = textAnswer(status, '<html><body>Server error</body></html>');
    const fetchStub = stubFetch(() => answer);

    expect(await submitFeedback(feedback)).toEqual({ kind: 'couldNotSubmit' });
    expect(answer.bodyUsed).toBe(false);
    expect(fetchStub).toHaveBeenCalledTimes(1);
  });

  it('could not submit when there is no answer', async () => {
    const fetchStub = stubFetch(() => {
      throw new TypeError('Failed to fetch');
    });

    expect(await submitFeedback(feedback)).toEqual({ kind: 'couldNotSubmit' });
    expect(fetchStub).toHaveBeenCalledTimes(1);
  });

  it('gives the field messages of a 422, keeping the first one of each field', async () => {
    const fetchStub = stubFetch(() =>
      jsonAnswer(422, {
        message: 'Some fields are invalid.',
        errors: [
          { field: 'rating', message: 'Choose a rating from 1 to 5.' },
          { field: 'email', message: 'First message.' },
          { field: 'email', message: 'Second message.' },
        ],
      }),
    );

    expect(await submitFeedback(feedback)).toEqual({
      kind: 'fieldErrors',
      messages: { rating: 'Choose a rating from 1 to 5.', email: 'First message.' },
    });
    expect(fetchStub).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['is not JSON', () => textAnswer(422, 'Unprocessable')],
    ['is empty', () => new Response(null, { status: 422 })],
    ['is null', () => jsonAnswer(422, null)],
    ['has no errors', () => jsonAnswer(422, { message: 'Bad body.', errors: [] })],
    ['has errors that are not a list', () => jsonAnswer(422, { message: 'x', errors: {} })],
    [
      'names an unknown field beside a known one',
      () =>
        jsonAnswer(422, {
          message: 'x',
          errors: [
            { field: 'email', message: 'Email is required.' },
            { field: 'phone', message: 'Phone is required.' },
          ],
        }),
    ],
    [
      'has a message that is not text',
      () => jsonAnswer(422, { message: 'x', errors: [{ field: 'email', message: 5 }] }),
    ],
    ['holds an empty entry', () => jsonAnswer(422, { message: 'x', errors: [null] })],
  ])('is not confirmed when the body of a 422 %s', async (_case, answer) => {
    const fetchStub = stubFetch(answer);

    expect(await submitFeedback(feedback)).toEqual({ kind: 'notConfirmed' });
    expect(fetchStub).toHaveBeenCalledTimes(1);
  });

  it.each([200, 400, 404, 405])('is not confirmed on status %s', async (status) => {
    // Even field errors count only on a 422.
    const errors = [{ field: 'email', message: 'Email is required.' }];
    stubFetch(() => jsonAnswer(status, { message: 'x', errors }));

    expect(await submitFeedback(feedback)).toEqual({ kind: 'notConfirmed' });
  });
});

const analyticsCalls = [
  {
    name: 'getOverallRating',
    load: getOverallRating,
    url: 'http://analytics.test:8001/api/analytics/overall',
    body: overall,
    data: overall,
    emptyBody: { average_rating: null, total_count: 0 },
    emptyData: { average_rating: null, total_count: 0 },
    wrongBodies: [
      { ...overall, average_rating: 4.0 },
      { ...overall, total_count: '12' },
      { total_count: 0 },
      { average_rating: null, total_count: 3 },
    ],
  },
  {
    name: 'getProductRatings',
    load: getProductRatings,
    url: 'http://analytics.test:8001/api/analytics/products',
    body: { products: [productRating] },
    data: [productRating],
    emptyBody: { products: [] },
    emptyData: [],
    wrongBodies: [
      { products: null },
      { products: [productRating, { ...productRating, average_rating: null }] },
      { products: [{ ...productRating, feedback_count: '12' }] },
      { products: [{ ...productRating, display_name: undefined }] },
    ],
  },
  {
    name: 'getFeedbackList',
    load: (signal) => getFeedbackList(signal, 'high'),
    url: 'http://analytics.test:8001/api/analytics/feedback?filter=high',
    body: { filter: 'high', items: [listItem] },
    data: [listItem],
    emptyBody: { filter: 'high', items: [] },
    emptyData: [],
    wrongBodies: [
      { filter: 'high' },
      { items: [listItem] },
      { filter: 'high', items: [{ ...listItem, created_at: 'yesterday 1' }] },
      { filter: 'high', items: [{ ...listItem, created_at: '2026-13-45T07:15:56Z' }] },
      { filter: 'high', items: [{ ...listItem, rating: '4' }] },
      { filter: 'high', items: [listItem, null] },
    ],
  },
];

describe.each(analyticsCalls)('$name', (call) => {
  it('sends one GET with no header and no credentials, and gives the data', async () => {
    const fetchStub = stubFetch(() => jsonAnswer(200, call.body));

    expect(await call.load()).toEqual({ kind: 'data', data: call.data });

    expect(fetchStub).toHaveBeenCalledTimes(1);
    const [url, options] = fetchStub.mock.calls[0];
    expect(url).toBe(call.url);
    expect(options.method).toBe('GET');
    expect(options.headers).toBeUndefined();
    expect(options.body).toBeUndefined();
    expect(options.credentials).toBe('omit');
  });

  it('gives empty data as data', async () => {
    stubFetch(() => jsonAnswer(200, call.emptyBody));

    expect(await call.load()).toEqual({ kind: 'data', data: call.emptyData });
  });

  it('could not load on any status but 200, without a second request', async () => {
    for (const status of [201, 400, 404, 422, 500, 503]) {
      const fetchStub = stubFetch(() => jsonAnswer(status, call.body));

      expect(await call.load()).toEqual({ kind: 'couldNotLoad' });
      expect(fetchStub).toHaveBeenCalledTimes(1);
    }
  });

  it('could not load when the body is not in the expected shape', async () => {
    for (const body of [null, [], 'text', ...call.wrongBodies]) {
      stubFetch(() => jsonAnswer(200, body));

      expect(await call.load(), JSON.stringify(body)).toEqual({ kind: 'couldNotLoad' });
    }
    stubFetch(() => textAnswer(200, '<html></html>'));
    expect(await call.load()).toEqual({ kind: 'couldNotLoad' });
  });

  it('could not load when there is no answer', async () => {
    const fetchStub = stubFetch(() => {
      throw new TypeError('Failed to fetch');
    });

    expect(await call.load()).toEqual({ kind: 'couldNotLoad' });
    expect(fetchStub).toHaveBeenCalledTimes(1);
  });
});

describe('what an analytics answer carries to the page', () => {
  it('drops an unexpected email, and any other extra field', async () => {
    const extra = { email: 'hidden@example.com', note: 'extra' };
    stubFetch(() => jsonAnswer(200, { ...overall, ...extra }));
    expect(await getOverallRating()).toEqual({ kind: 'data', data: overall });

    stubFetch(() => jsonAnswer(200, { products: [{ ...productRating, ...extra }], ...extra }));
    expect(await getProductRatings()).toEqual({ kind: 'data', data: [productRating] });

    stubFetch(() => jsonAnswer(200, { filter: 'low', items: [{ ...listItem, ...extra }] }));
    expect(await getFeedbackList(undefined, 'low')).toEqual({ kind: 'data', data: [listItem] });
  });
});

describe('the 10-second limit and the cancel signal', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    // Every ending clears its timer.
    expect(vi.getTimerCount()).toBe(0);
  });

  const calls = [
    ['submitFeedback', () => submitFeedback(feedback), 422],
    ...analyticsCalls.map((call) => [call.name, call.load, 200]),
  ];

  // fetch never settles here, not even when the request is aborted.
  it.each(calls)('%s times out at 10 seconds with no answer', async (_name, start) => {
    const fetchStub = stubFetch(never);
    const watched = watch(start());

    await vi.advanceTimersByTimeAsync(9_999);
    expect(watched.result).toBeUndefined();
    await vi.advanceTimersByTimeAsync(1);

    expect(watched.result).toEqual({ kind: 'timeout' });
    expect(fetchStub.mock.calls[0][1].signal.aborted).toBe(true);
    await vi.advanceTimersByTimeAsync(60_000);
    expect(fetchStub).toHaveBeenCalledTimes(1);
  });

  it.each(calls)('%s times out when the body never finishes', async (_name, start, status) => {
    stubFetch(() => ({ status, json: never }));
    const watched = watch(start());

    await vi.advanceTimersByTimeAsync(10_000);

    expect(watched.result).toEqual({ kind: 'timeout' });
  });

  it.each(analyticsCalls)('$name is cancelled before the answer', async ({ load }) => {
    stubFetch(never);
    const page = new AbortController();
    const watched = watch(load(page.signal));

    await vi.advanceTimersByTimeAsync(5_000);
    page.abort();
    await vi.advanceTimersByTimeAsync(0);
    expect(watched.result).toEqual({ kind: 'cancelled' });

    // The limit passes later and changes nothing.
    await vi.advanceTimersByTimeAsync(60_000);
    expect(watched.result).toEqual({ kind: 'cancelled' });
  });

  it.each(analyticsCalls)('$name is cancelled while the body is read', async ({ load }) => {
    stubFetch(() => ({ status: 200, json: never }));
    const page = new AbortController();
    const watched = watch(load(page.signal));

    await vi.advanceTimersByTimeAsync(1);
    page.abort();
    await vi.advanceTimersByTimeAsync(0);

    expect(watched.result).toEqual({ kind: 'cancelled' });
  });

  it('stays a timeout when the page cancels after the limit has passed', async () => {
    stubFetch(never);
    const page = new AbortController();
    const watched = watch(getOverallRating(page.signal));

    await vi.advanceTimersByTimeAsync(10_000);
    page.abort();
    await vi.advanceTimersByTimeAsync(0);

    expect(watched.result).toEqual({ kind: 'timeout' });
  });

  it('sends nothing when the page has cancelled already', async () => {
    const fetchStub = stubFetch(never);

    expect(await getOverallRating(AbortSignal.abort())).toEqual({ kind: 'cancelled' });
    expect(fetchStub).not.toHaveBeenCalled();
  });
});
