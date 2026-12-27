import SectionState from './SectionState.jsx';
import useSectionReload from './useSectionReload.js';
import '../styles/ProductRatingsTable.css';

/** state: { status, rows, error }. The rows keep the API's order. */
export default function ProductRatingsTable({ state, onRetry }) {
  const { headingRef, bodyRef, bodyStyle, retry } = useSectionReload(state.status, onRetry);

  return (
    <section
      className="panel"
      aria-labelledby="products-heading"
      aria-busy={state.status === 'loading'}
      data-testid="products-section"
    >
      <h2 id="products-heading" ref={headingRef} tabIndex={-1}>
        Ratings by product
      </h2>
      <div ref={bodyRef} style={bodyStyle}>
        {state.status === 'failed' ? (
          <SectionState id="products" status="failed" error={state.error} onRetry={retry} />
        ) : (
          <table className="table">
            <caption className="visually-hidden">Ratings by product</caption>
            <thead>
              <tr>
                <th scope="col">Product</th>
                <th scope="col" className="is-number">
                  Feedbacks
                </th>
                <th scope="col" className="is-number">
                  Average
                </th>
              </tr>
            </thead>
            <tbody>
              <ProductRows state={state} />
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}

function ProductRows({ state }) {
  if (state.status === 'loading' || state.rows.length === 0) {
    return (
      <tr>
        <td colSpan={3}>
          {state.status === 'loading' ? (
            <SectionState id="products" status="loading" />
          ) : (
            <p className="section-empty">No feedback yet.</p>
          )}
        </td>
      </tr>
    );
  }
  return state.rows.map((row) => (
    <tr key={row.product_key}>
      <td>{row.display_name}</td>
      <td className="is-number">{row.feedback_count}</td>
      <td className="is-number">{row.average_rating}</td>
    </tr>
  ));
}
