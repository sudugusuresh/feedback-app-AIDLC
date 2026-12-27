import { WarningIcon } from './Icons.jsx';
import '../styles/SectionState.css';

/** What a dashboard section shows while loading or after a failure. id names its test id. */
export default function SectionState({ id, status, error, onRetry }) {
  if (status === 'loading') return <p className="section-loading">Loading…</p>;

  return (
    <div className="section-error" role="alert">
      <WarningIcon />
      <p>{error}</p>
      <button
        type="button"
        className="button-secondary"
        onClick={onRetry}
        data-testid={`${id}-retry-button`}
      >
        Try again
      </button>
    </div>
  );
}
