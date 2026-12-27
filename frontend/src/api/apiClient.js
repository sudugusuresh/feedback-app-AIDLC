// The only part of the UI that contacts the two APIs. Each call is sent once, and every ending
// is one of the results below: nothing here ever throws to a page.
//
//   submitFeedback      { kind: 'success' }
//                       { kind: 'fieldErrors', messages }   the API's messages, by field name
//                       { kind: 'couldNotSubmit' } | { kind: 'timeout' } | { kind: 'notConfirmed' }
//   the analytics calls { kind: 'data', data }
//                       { kind: 'couldNotLoad' } | { kind: 'timeout' }
//                       { kind: 'cancelled' }               the page stopped the call itself

const SUBMISSION_API = import.meta.env.VITE_SUBMISSION_API_URL;
const ANALYTICS_API = import.meta.env.VITE_ANALYTICS_API_URL;

const TIME_LIMIT_MS = 10_000;
const FORM_FIELDS = ['product', 'email', 'comment', 'rating'];
const ISO_TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;

/**
 * Sends one request and turns its answer into a result.
 *
 * The time limit covers the whole call, reading the body included. The first of three things
 * decides the result: the answer, the timer or the page's cancel signal. The timer and the
 * signal end the wait themselves, because a body may never finish and an aborted request does
 * not say who aborted it.
 */
function callApi(url, options, { readAnswer, noAnswer, cancelSignal }) {
  return new Promise((resolve) => {
    if (cancelSignal?.aborted) {
      resolve({ kind: 'cancelled' });
      return;
    }

    const request = new AbortController();
    const finish = (result) => {
      clearTimeout(timer);
      cancelSignal?.removeEventListener('abort', cancel);
      resolve(result);
    };
    const stop = (kind) => {
      finish({ kind });
      request.abort();
    };
    const cancel = () => stop('cancelled');
    const timer = setTimeout(() => stop('timeout'), TIME_LIMIT_MS);
    cancelSignal?.addEventListener('abort', cancel);

    const send = async () => {
      const response = await fetch(url, {
        ...options,
        credentials: 'omit',
        signal: request.signal,
      });
      return readAnswer(response);
    };
    send().then(finish, () => finish({ kind: noAnswer }));
  });
}

const isObject = (value) => typeof value === 'object' && value !== null;
const isText = (value) => typeof value === 'string';

/** The body as JSON, or undefined when it cannot be read as JSON. */
async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return undefined;
  }
}

/** The messages by field, or undefined when the body does not name form fields only. */
function readFieldMessages(body) {
  const errors = body?.errors;
  if (!Array.isArray(errors) || errors.length === 0) return undefined;

  const messages = {};
  for (const error of errors) {
    const isFieldError =
      FORM_FIELDS.includes(error?.field) && isText(error.message) && error.message.trim() !== '';
    if (!isFieldError) return undefined;
    messages[error.field] ??= error.message;
  }
  return messages;
}

async function readSubmissionAnswer(response) {
  if (response.status === 201) return { kind: 'success' };
  if (response.status >= 500 && response.status <= 599) return { kind: 'couldNotSubmit' };
  if (response.status !== 422) return { kind: 'notConfirmed' };

  const messages = readFieldMessages(await readJson(response));
  return messages ? { kind: 'fieldErrors', messages } : { kind: 'notConfirmed' };
}

/** Sends one feedback. The rating is a number, so it goes out as a JSON whole number. */
export function submitFeedback({ product, email, comment, rating }) {
  return callApi(
    `${SUBMISSION_API}/api/feedback`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product, email, comment, rating }),
    },
    { readAnswer: readSubmissionAnswer, noAnswer: 'couldNotSubmit' },
  );
}

// Each reader below returns only the fields the page uses, or undefined when the body is not in
// the expected shape. Any other field, such as an unexpected email, is never copied.

function readOverallRating(body) {
  if (!isObject(body) || !Number.isInteger(body.total_count)) return undefined;
  if (body.average_rating !== null && !isText(body.average_rating)) return undefined;
  if (body.total_count > 0 && !body.average_rating) return undefined;
  return { average_rating: body.average_rating, total_count: body.total_count };
}

function readProductRating(item) {
  const isExpected =
    isObject(item) &&
    isText(item.product_key) &&
    isText(item.display_name) &&
    Number.isInteger(item.feedback_count) &&
    isText(item.average_rating) &&
    item.average_rating !== '';
  if (!isExpected) return undefined;

  const { product_key, display_name, feedback_count, average_rating } = item;
  return { product_key, display_name, feedback_count, average_rating };
}

function readFeedback(item) {
  const isExpected =
    isObject(item) &&
    Number.isInteger(item.id) &&
    isText(item.product) &&
    Number.isInteger(item.rating) &&
    isText(item.comment) &&
    isText(item.created_at) &&
    ISO_TIME.test(item.created_at) &&
    !Number.isNaN(Date.parse(item.created_at));
  if (!isExpected) return undefined;

  const { id, product, rating, comment, created_at } = item;
  return { id, product, rating, comment, created_at };
}

function readList(list, readItem) {
  if (!Array.isArray(list)) return undefined;
  const items = list.map(readItem);
  return items.includes(undefined) ? undefined : items;
}

const readProductRatings = (body) => readList(body?.products, readProductRating);
const readFeedbackList = (body) =>
  isText(body?.filter) ? readList(body.items, readFeedback) : undefined;

function loadAnalytics(path, readBody, cancelSignal) {
  const readAnswer = async (response) => {
    const data = response.status === 200 ? readBody(await readJson(response)) : undefined;
    return data === undefined ? { kind: 'couldNotLoad' } : { kind: 'data', data };
  };
  return callApi(
    `${ANALYTICS_API}/api/analytics/${path}`,
    { method: 'GET' },
    { readAnswer, noAnswer: 'couldNotLoad', cancelSignal },
  );
}

/** data: { average_rating, total_count } */
export function getOverallRating(cancelSignal) {
  return loadAnalytics('overall', readOverallRating, cancelSignal);
}

/** data: a list of { product_key, display_name, feedback_count, average_rating } */
export function getProductRatings(cancelSignal) {
  return loadAnalytics('products', readProductRatings, cancelSignal);
}

/** filter: 'recent', 'high' or 'low'. data: a list of { id, product, rating, comment, created_at } */
export function getFeedbackList(cancelSignal, filter) {
  return loadAnalytics(`feedback?filter=${filter}`, readFeedbackList, cancelSignal);
}
