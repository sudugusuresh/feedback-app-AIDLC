// @vitest-environment node
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const css = readFileSync(new URL('../src/styles/tokens.css', import.meta.url), 'utf8');
const colours = Object.fromEntries(
  [...css.matchAll(/--color-([a-z-]+):\s*(#[0-9a-f]{6});/gi)].map(([, name, value]) => [
    name,
    value,
  ]),
);

// Relative luminance and contrast ratio, as WCAG 2.1 defines them.
function luminance(hex) {
  const [red, green, blue] = [1, 3, 5].map((start) => {
    const channel = parseInt(hex.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

function contrast(first, second) {
  const [lighter, darker] = [luminance(first), luminance(second)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

// The targets of design-system-mapping.md: 4.5 for text, 3 for borders and the focus ring.
// White text uses --color-bg.
const pairs = [
  ['text', 'bg', 4.5],
  ['text', 'surface', 4.5],
  ['text', 'success-bg', 4.5],
  ['text', 'error-bg', 4.5],
  ['text', 'readonly-bg', 4.5],
  ['text-muted', 'bg', 4.5],
  ['text-muted', 'surface', 4.5],
  ['border', 'bg', 3],
  ['primary', 'bg', 4.5],
  ['primary-hover', 'bg', 4.5],
  ['focus', 'bg', 3],
  ['focus', 'surface', 3],
  ['focus', 'success-bg', 3],
  ['focus', 'error-bg', 3],
  ['success', 'success-bg', 4.5],
  ['error', 'bg', 4.5],
  ['error', 'error-bg', 4.5],
  ['bg', 'disabled', 4.5],
];

describe('the colours in tokens.css', () => {
  it('computes the ratio as WCAG does', () => {
    expect(contrast('#000000', '#ffffff')).toBeCloseTo(21, 5);
    expect(contrast('#777777', '#ffffff')).toBeCloseTo(4.48, 2);
  });

  it.each(pairs)('%s on %s reaches %s:1', (first, second, target) => {
    expect(contrast(colours[first], colours[second])).toBeGreaterThanOrEqual(target);
  });
});
