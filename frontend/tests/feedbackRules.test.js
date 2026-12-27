// @vitest-environment node
import { describe, expect, it } from 'vitest';
import {
  checkFeedback,
  checkField,
  countCharacters,
  trimText,
} from '../src/rules/feedbackRules.js';

const validFeedback = {
  product: 'Phone X',
  email: 'ravi@example.com',
  rating: 4,
  comment: 'Great battery',
};

describe('checkFeedback', () => {
  it('gives no message when every field passes', () => {
    expect(checkFeedback(validFeedback)).toEqual({});
  });

  it('gives one message for every failing field', () => {
    expect(checkFeedback({ product: ' ', email: '', rating: null, comment: '\n' })).toEqual({
      product: 'Product is required.',
      email: 'Email is required.',
      rating: 'Choose a rating from 1 to 5.',
      comment: 'Comment is required.',
    });
  });
});

describe('checkField', () => {
  it('shows the first rule a field fails, in the agreed order', () => {
    const longWithEmail = `${'x'.repeat(1001)} ravi@example.com`;

    expect(checkField('product', longWithEmail)).toBe('Product must be 100 characters or fewer.');
    expect(checkField('comment', longWithEmail)).toBe('Comment must be 1000 characters or fewer.');
    // For the email, the format comes before the length.
    expect(checkField('email', 'x'.repeat(300))).toBe(
      'Enter an email address like name@example.com.',
    );
  });

  it.each([1, 2, 3, 4, 5])('accepts the rating %s', (rating) => {
    expect(checkField('rating', rating)).toBeUndefined();
  });

  it.each([null, 0, 6, 3.5, '4', true])('refuses the rating %j', (rating) => {
    expect(checkField('rating', rating)).toBe('Choose a rating from 1 to 5.');
  });

  it.each(['name@company.co-uk', 'a@b.c0mm'])('refuses the email %s', (email) => {
    expect(checkField('email', email)).toBe('Enter an email address like name@example.com.');
  });

  it('accepts the email name@company.co.uk', () => {
    expect(checkField('email', 'name@company.co.uk')).toBeUndefined();
  });

  it('does not count U+017F and U+212A as letters', () => {
    for (const email of ['\u017fam@example.com', 'ravi@example.co\u212a']) {
      expect(checkField('email', email)).toBe('Enter an email address like name@example.com.');
    }
    expect(checkField('comment', 'ravi@example.\u212a\u212a')).toBeUndefined();
  });
});

describe('trimText and countCharacters', () => {
  it('trims every White_Space character and U+FEFF, also those trim() keeps', () => {
    const edges =
      '\t\n\v\f\r \u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008' +
      '\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff';

    expect(trimText(`${edges}Phone  X${edges}`)).toBe('Phone  X');
    expect(trimText(edges)).toBe('');
    // U+200B (zero width space) is not White_Space, so it stays.
    expect(trimText('\u200bPhone\u200b')).toBe('\u200bPhone\u200b');
  });

  it('counts code points after trimming, so an emoji counts as one', () => {
    expect(countCharacters('  😀a😀 \u0085')).toBe(3);
    expect(countCharacters('')).toBe(0);
  });
});
