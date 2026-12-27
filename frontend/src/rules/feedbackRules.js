// The browser-side copy of the submission API's field rules (submission-api/app/validation.py).
// Pure functions: no state and no network. Both sides are tested with shared/examples/.

export const PRODUCT_MAX = 100;
export const EMAIL_MAX = 254;
export const COMMENT_MAX = 1000;

/** The order of the fields on the form, used to find the first field with a message. */
export const FIELD_ORDER = ['product', 'email', 'rating', 'comment'];

const REMOVE_EMAIL = 'Please remove the email address from this field.';

// Unicode White_Space plus U+FEFF. String.prototype.trim() is not used: it keeps U+0085.
const TRIMMED_CODES = new Set([
  0x0009, 0x000a, 0x000b, 0x000c, 0x000d, 0x0020, 0x0085, 0x00a0, 0x1680, 0x2000, 0x2001, 0x2002,
  0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f, 0x205f,
  0x3000, 0xfeff,
]);

// Letters are only A to Z and a to z. There is no ignore-case flag, because case folding would
// let U+017F and U+212A count as letters.
const EMAIL_SHAPE = '[A-Za-z0-9._%+\\-]+@[A-Za-z0-9.\\-]*\\.[A-Za-z]{2,}';
const CONTAINS_EMAIL = new RegExp(EMAIL_SHAPE);
const IS_EMAIL = new RegExp(`^${EMAIL_SHAPE}$`);

/** Removes the trimmed characters from both ends of the text. */
export function trimText(text) {
  let start = 0;
  let end = text.length;
  while (start < end && TRIMMED_CODES.has(text.charCodeAt(start))) start += 1;
  while (end > start && TRIMMED_CODES.has(text.charCodeAt(end - 1))) end -= 1;
  return text.slice(start, end);
}

/** The length the limits apply to: Unicode code points after trimming. */
export function countCharacters(text) {
  return [...trimText(text)].length;
}

const isBlank = (text) => trimText(text) === '';
const isLongerThan = (limit) => (text) => countCharacters(text) > limit;
const containsEmail = (text) => CONTAINS_EMAIL.test(text);
const isNotEmail = (text) => !IS_EMAIL.test(trimText(text));
const isNotRating = (value) => !Number.isInteger(value) || value < 1 || value > 5;

// For each field, in order: the check that finds the problem, and its message.
const RULES = {
  product: [
    [isBlank, 'Product is required.'],
    [isLongerThan(PRODUCT_MAX), `Product must be ${PRODUCT_MAX} characters or fewer.`],
    [containsEmail, REMOVE_EMAIL],
  ],
  email: [
    [isBlank, 'Email is required.'],
    [isNotEmail, 'Enter an email address like name@example.com.'],
    [isLongerThan(EMAIL_MAX), `Email must be ${EMAIL_MAX} characters or fewer.`],
  ],
  rating: [[isNotRating, 'Choose a rating from 1 to 5.']],
  comment: [
    [isBlank, 'Comment is required.'],
    [isLongerThan(COMMENT_MAX), `Comment must be ${COMMENT_MAX} characters or fewer.`],
    [containsEmail, REMOVE_EMAIL],
  ],
};

/** The message of the first rule the field fails, or undefined when it passes them all. */
export function checkField(field, value) {
  return RULES[field].find(([hasProblem]) => hasProblem(value))?.[1];
}

/** The messages of the failing fields, by field name. An empty object means all four pass. */
export function checkFeedback(values) {
  const messages = {};
  for (const field of FIELD_ORDER) {
    const message = checkField(field, values[field]);
    if (message) messages[field] = message;
  }
  return messages;
}
