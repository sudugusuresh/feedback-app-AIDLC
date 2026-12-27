import { useRef, useState } from 'react';

const MIN_HEIGHT = 120;

/**
 * What the three dashboard sections share when they reload:
 * - the body keeps its earlier height while loading, at least 120 px, so the page stays still;
 * - "Try again" disappears, so focus moves to the section's heading.
 */
export default function useSectionReload(status, onRetry) {
  const headingRef = useRef(null);
  const bodyRef = useRef(null);
  const [height, setHeight] = useState(MIN_HEIGHT);

  // Called just before the section starts to reload.
  const keepHeight = () => setHeight(Math.max(MIN_HEIGHT, bodyRef.current.offsetHeight));

  const retry = () => {
    keepHeight();
    headingRef.current.focus();
    onRetry();
  };

  const bodyStyle = status === 'loading' ? { minHeight: height } : undefined;
  return { headingRef, bodyRef, bodyStyle, keepHeight, retry };
}
