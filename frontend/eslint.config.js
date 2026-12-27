import js from '@eslint/js';
import prettier from 'eslint-config-prettier/flat';
import react from 'eslint-plugin-react';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';

const NETWORK_MESSAGE = 'Only src/api/apiClient.js may call the APIs.';
const STORAGE_MESSAGE = 'The UI keeps nothing in browser storage.';

const network = ['fetch', 'XMLHttpRequest'].map((name) => ({ name, message: NETWORK_MESSAGE }));
const storage = ['localStorage', 'sessionStorage'].map((name) => ({
  name,
  message: STORAGE_MESSAGE,
}));

// Refuses each name on its own and through window, globalThis and self.
function refuse(names) {
  const properties = ['window', 'globalThis', 'self'].flatMap((object) =>
    names.map(({ name, message }) => ({ object, property: name, message })),
  );
  return {
    'no-restricted-globals': ['error', ...names],
    'no-restricted-properties': ['error', ...properties],
  };
}

export default [
  { ignores: ['node_modules/', 'dist/', 'coverage/'] },
  js.configs.recommended,
  react.configs.flat.recommended,
  react.configs.flat['jsx-runtime'],
  reactHooks.configs.flat.recommended,
  {
    files: ['**/*.{js,jsx}'],
    settings: { react: { version: 'detect' } },
    rules: {
      'no-console': 'error',
      'react/no-danger': 'error',
      // Needs the prop-types package, which is not one of the approved packages.
      'react/prop-types': 'off',
      ...refuse([...network, ...storage]),
    },
  },
  {
    files: ['src/**/*.{js,jsx}'],
    languageOptions: { globals: globals.browser },
  },
  {
    files: ['tests/**/*.{js,jsx}'],
    languageOptions: { globals: { ...globals.browser, ...globals.node } },
  },
  {
    files: ['*.js', 'config/**/*.js'],
    languageOptions: { globals: globals.node },
  },
  {
    files: ['src/api/apiClient.js'],
    rules: refuse(storage),
  },
  prettier,
];
