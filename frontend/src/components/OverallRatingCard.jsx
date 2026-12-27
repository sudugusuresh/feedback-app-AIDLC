import SectionState from './SectionState.jsx';
import useSectionReload from './useSectionReload.js';
import '../styles/OverallRatingCard.css';

/** state: { status, average, count, error }. The average is the API's text, shown as it is. */
export default function OverallRatingCard({ state, onRetry }) {
  const { headingRef, bodyRef, bodyStyle, retry } = useSectionReload(state.status, onRetry);

  return (
    <section
      className="card overall-card"
      aria-labelledby="overall-heading"
      aria-busy={state.status === 'loading'}
      data-testid="overall-section"
    >
      <h2 id="overall-heading" ref={headingRef} tabIndex={-1}>
        Overall rating
      </h2>
      <div ref={bodyRef} className="overall-body" style={bodyStyle}>
        {state.status === 'loaded' ? (
          <OverallRating average={state.average} count={state.count} />
        ) : (
          <SectionState id="overall" status={state.status} error={state.error} onRetry={retry} />
        )}
      </div>
    </section>
  );
}

function OverallRating({ average, count }) {
  if (count === 0) {
    return (
      <>
        <p className="overall-average" aria-hidden="true">
          – / 5
        </p>
        <p>No feedback yet</p>
      </>
    );
  }
  return (
    <>
      <p className="overall-average">
        <span aria-hidden="true">{average} / 5</span>
        <span className="visually-hidden">{average} out of 5</span>
      </p>
      <p>
        from {count} {count === 1 ? 'feedback' : 'feedbacks'}
      </p>
    </>
  );
}
