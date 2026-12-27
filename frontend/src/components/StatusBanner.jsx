import { CheckIcon, WarningIcon } from './Icons.jsx';
import '../styles/StatusBanner.css';

/** The message above the form. kind is 'success' or 'error'; onRetry adds "Try again". */
export default function StatusBanner({ kind, message, onRetry, ref }) {
  const isSuccess = kind === 'success';

  return (
    <div
      ref={ref}
      className={`banner banner-${kind}`}
      role={isSuccess ? 'status' : 'alert'}
      tabIndex={-1}
    >
      {isSuccess ? <CheckIcon /> : <WarningIcon />}
      <p>{message}</p>
      {onRetry && (
        <button
          type="button"
          className="button-secondary"
          onClick={onRetry}
          data-testid="status-banner-retry-button"
        >
          Try again
        </button>
      )}
    </div>
  );
}
