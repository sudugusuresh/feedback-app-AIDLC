const MAX_CHARACTERS = 200;

/**
 * Shortens a comment of more than 200 code points to its first 200, then back to the last
 * space within them when there is one, and adds "…". A shorter comment is returned unchanged.
 */
export function cutComment(comment) {
  const characters = [...comment];
  if (characters.length <= MAX_CHARACTERS) return { text: comment, isCut: false };

  const kept = characters.slice(0, MAX_CHARACTERS);
  const lastSpace = kept.lastIndexOf(' ');
  const end = lastSpace === -1 ? MAX_CHARACTERS : lastSpace;
  return { text: `${kept.slice(0, end).join('')}…`, isCut: true };
}
