import { Link } from 'react-router';

/** Shown for any address that is not one of the two pages. */
export default function NotFoundPage() {
  return (
    <>
      <h1>Page not found</h1>
      <p>There is no page at this address.</p>
      <p>
        Go to{' '}
        <Link to="/feedback" data-testid="not-found-feedback-link">
          Give feedback
        </Link>{' '}
        or{' '}
        <Link to="/analytics" data-testid="not-found-analytics-link">
          Analytics
        </Link>
        .
      </p>
    </>
  );
}
