import { Link } from 'react-router';
import FeedbackCard from './FeedbackCard.jsx';
import FilterToggle, { FILTER_NAMES } from './FilterToggle.jsx';
import SectionState from './SectionState.jsx';
import useSectionReload from './useSectionReload.js';
import '../styles/FeedbackList.css';

function describeList(state, filter) {
  if (state.status !== 'loaded') return '';
  const count = state.items.length;
  if (count === 0) return 'No feedback yet';
  return `Showing ${count} ${count === 1 ? 'feedback' : 'feedbacks'}, ${FILTER_NAMES[filter]}`;
}

/** state: { status, items, error }. onRetry repeats the request for the filter now chosen. */
export default function FeedbackList({ filter, onFilterChange, state, onRetry }) {
  const { headingRef, bodyRef, bodyStyle, keepHeight, retry } = useSectionReload(
    state.status,
    onRetry,
  );

  const changeFilter = (newFilter) => {
    keepHeight();
    onFilterChange(newFilter);
  };

  return (
    <section
      className="panel"
      aria-labelledby="list-heading"
      aria-busy={state.status === 'loading'}
      data-testid="list-section"
    >
      <h2 id="list-heading" ref={headingRef} tabIndex={-1}>
        Feedback
      </h2>
      <FilterToggle filter={filter} onFilterChange={changeFilter} />
      <p className="visually-hidden" aria-live="polite" data-testid="feedback-list-announcement">
        {describeList(state, filter)}
      </p>
      <div ref={bodyRef} style={bodyStyle}>
        {state.status === 'loaded' ? (
          <Feedbacks items={state.items} />
        ) : (
          <SectionState id="list" status={state.status} error={state.error} onRetry={retry} />
        )}
      </div>
    </section>
  );
}

function Feedbacks({ items }) {
  if (items.length === 0) {
    return (
      <div className="feedback-list-empty">
        <p className="section-empty">No feedback yet.</p>
        <Link to="/feedback" data-testid="feedback-list-empty-link">
          Give feedback
        </Link>
      </div>
    );
  }
  return (
    <ul className="feedback-cards">
      {items.map((feedback) => (
        <li key={feedback.id}>
          <FeedbackCard feedback={feedback} />
        </li>
      ))}
    </ul>
  );
}
