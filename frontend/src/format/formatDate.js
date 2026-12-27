// A fixed list, so the result does not depend on the browser's language.
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const twoDigits = (number) => String(number).padStart(2, '0');

/** Shows an ISO 8601 time in the browser's time zone, for example "24 Dec 2026, 14:05". */
export function formatDate(isoText) {
  const date = new Date(isoText);
  const day = `${date.getDate()} ${MONTHS[date.getMonth()]} ${date.getFullYear()}`;
  return `${day}, ${twoDigits(date.getHours())}:${twoDigits(date.getMinutes())}`;
}
