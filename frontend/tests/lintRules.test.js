// @vitest-environment node
import { fileURLToPath } from 'node:url';
import { ESLint } from 'eslint';
import { describe, expect, it } from 'vitest';

const eslint = new ESLint({ cwd: fileURLToPath(new URL('..', import.meta.url)) });

async function rulesBroken(code, filePath) {
  const [result] = await eslint.lintText(`${code}\n`, { filePath });
  return result.messages.map((message) => message.ruleId);
}

const throughEachObject = (name) => [name, `window.${name}`, `globalThis.${name}`, `self.${name}`];

describe('the lint rules', () => {
  it.each([...throughEachObject('fetch'), ...throughEachObject('XMLHttpRequest')])(
    'refuse %s outside apiClient.js and allow it there',
    async (name) => {
      const code = `export const used = ${name};`;

      expect(await rulesBroken(code, 'src/pages/Example.jsx')).toEqual([
        expect.stringMatching(/^no-restricted-(globals|properties)$/),
      ]);
      expect(await rulesBroken(code, 'src/api/apiClient.js')).toEqual([]);
    },
  );

  it.each([...throughEachObject('localStorage'), ...throughEachObject('sessionStorage')])(
    'refuse %s everywhere',
    async (name) => {
      for (const filePath of ['src/pages/Example.jsx', 'src/api/apiClient.js']) {
        expect(await rulesBroken(`export const used = ${name};`, filePath)).toEqual([
          expect.stringMatching(/^no-restricted-(globals|properties)$/),
        ]);
      }
    },
  );

  it('refuse HTML built from data and console output', async () => {
    const html = 'export const Example = () => <p dangerouslySetInnerHTML={{ __html: "x" }} />;';

    expect(await rulesBroken(html, 'src/pages/Example.jsx')).toEqual(['react/no-danger']);
    expect(await rulesBroken("console.log('x');", 'src/api/apiClient.js')).toEqual(['no-console']);
  });
});
