export const BASE_URL_SETTINGS = ['VITE_SUBMISSION_API_URL', 'VITE_ANALYTICS_API_URL'];

const HOST_NAME = '[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?';
const IPV6_HOST = '\\[[0-9A-Fa-f:.]+\\]';
const BASE_URL_SHAPE = new RegExp(`^https?://(?:${HOST_NAME}|${IPV6_HOST})(?::[0-9]{1,5})?$`);

// The text is judged as written: a parsed address would hide a trailing slash.
// Parsing it as well refuses what the shape alone lets through, such as port 99999.
function isBaseUrl(value) {
  return typeof value === 'string' && BASE_URL_SHAPE.test(value) && URL.canParse(value);
}

/**
 * Stops the start or build when a base URL setting is missing or invalid.
 * The error names the setting. It does not repeat the value.
 */
export function checkBaseUrls(settings) {
  for (const name of BASE_URL_SETTINGS) {
    if (!settings[name]) {
      throw new Error(`${name} is missing. Set it in frontend/.env (see frontend/.env.example).`);
    }
    if (!isBaseUrl(settings[name])) {
      throw new Error(
        `${name} is not a valid base URL. Use http or https, a host and an optional port, ` +
          'with nothing after it, not even a slash. Example: http://127.0.0.1:8000',
      );
    }
  }
}
