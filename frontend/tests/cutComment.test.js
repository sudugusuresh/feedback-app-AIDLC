// @vitest-environment node
import { describe, expect, it } from 'vitest';
import { cutComment } from '../src/format/cutComment.js';

describe('cutComment', () => {
  it('returns a comment of 200 code points unchanged', () => {
    const comment = `${'word '.repeat(39)}words`;

    expect([...comment]).toHaveLength(200);
    expect(cutComment(comment)).toEqual({ text: comment, isCut: false });
  });

  it('cuts a comment of 201 code points back to the last space', () => {
    const comment = `${'a'.repeat(150)} ${'b'.repeat(50)}`;

    expect([...comment]).toHaveLength(201);
    expect(cutComment(comment)).toEqual({ text: `${'a'.repeat(150)}…`, isCut: true });
  });

  it('cuts at 200 when there is no space', () => {
    expect(cutComment('a'.repeat(201))).toEqual({ text: `${'a'.repeat(200)}…`, isCut: true });
  });

  it('counts an emoji as one character and never splits it', () => {
    expect(cutComment('😀'.repeat(200)).isCut).toBe(false);
    expect(cutComment('😀'.repeat(201)).text).toBe(`${'😀'.repeat(200)}…`);
  });

  it('keeps line breaks and counts each as one character', () => {
    const comment = `first line\n${'a'.repeat(190)}`;

    expect(cutComment(comment).text).toBe('first…');
    expect(cutComment(`${'\n'.repeat(5)}${'a'.repeat(196)}`).text).toBe(
      `${'\n'.repeat(5)}${'a'.repeat(195)}…`,
    );
  });
});
