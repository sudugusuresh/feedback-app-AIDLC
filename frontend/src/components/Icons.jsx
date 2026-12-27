// Both icons are decorative: the text beside them always carries the meaning.

export function CheckIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
      <path d="M4.5 8.3l2.4 2.4 4.6-5" fill="none" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

export function WarningIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M8 1.5l7 12.5H1z" fill="none" stroke="currentColor" strokeWidth="1.5" />
      <path d="M8 6v4" stroke="currentColor" strokeWidth="1.5" />
      <circle cx="8" cy="12" r="0.9" fill="currentColor" />
    </svg>
  );
}
