// @vitest-environment node
import { describe, expect, it } from 'vitest';
import { formatDate } from '../src/format/formatDate.js';

describe('formatDate (tests run in Asia/Kolkata, UTC+5:30)', () => {
  it.each([
    ['01', 'Jan'],
    ['02', 'Feb'],
    ['03', 'Mar'],
    ['04', 'Apr'],
    ['05', 'May'],
    ['06', 'Jun'],
    ['07', 'Jul'],
    ['08', 'Aug'],
    ['09', 'Sep'],
    ['10', 'Oct'],
    ['11', 'Nov'],
    ['12', 'Dec'],
  ])('shows month %s as %s', (month, name) => {
    expect(formatDate(`2026-${month}-15T08:35:00Z`)).toBe(`15 ${name} 2026, 14:05`);
  });

  it('shows a one-digit day without a zero', () => {
    expect(formatDate('2026-09-05T08:35:59.123456Z')).toBe('5 Sep 2026, 14:05');
  });

  it('shows the local date, hour and minute when the UTC date is another day', () => {
    expect(formatDate('2026-12-31T18:35:00Z')).toBe('1 Jan 2027, 00:05');
  });
});
