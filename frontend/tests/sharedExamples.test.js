// @vitest-environment node
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { checkField } from '../src/rules/feedbackRules.js';

// The files belong to the submission API. The table in shared/examples/README.md says which
// fields an example without `field` applies to and which message a rejected one must give.
const REMOVE_EMAIL = 'Please remove the email address from this field.';
const FILES = {
  'email-in-text.json': {
    fields: ['product', 'comment'],
    messages: { product: REMOVE_EMAIL, email: REMOVE_EMAIL, comment: REMOVE_EMAIL },
  },
  'length.json': {
    fields: [],
    messages: {
      product: 'Product must be 100 characters or fewer.',
      email: 'Email must be 254 characters or fewer.',
      comment: 'Comment must be 1000 characters or fewer.',
    },
  },
  'trimming.json': {
    fields: ['product', 'comment'],
    messages: {
      product: 'Product is required.',
      email: 'Email is required.',
      comment: 'Comment is required.',
    },
  },
  'email-format.json': {
    fields: ['email'],
    messages: { email: 'Enter an email address like name@example.com.' },
  },
};

function readCases(fileName) {
  const address = new URL(`../../shared/examples/${fileName}`, import.meta.url);
  const examples = JSON.parse(readFileSync(address, 'utf8'));
  return examples.flatMap((example) => {
    const fields = example.field ? [example.field] : FILES[fileName].fields;
    if (fields.length === 0) throw new Error(`An example in ${fileName} names no field.`);
    return fields.map((field) => ({ ...example, field }));
  });
}

describe.each(Object.keys(FILES))('shared/examples/%s', (fileName) => {
  it.each(readCases(fileName))('$field: $expected: $reason', ({ input, expected, field }) => {
    expect(['accept', 'reject']).toContain(expected);
    const message = expected === 'reject' ? FILES[fileName].messages[field] : undefined;

    expect(checkField(field, input)).toBe(message);
  });
});
