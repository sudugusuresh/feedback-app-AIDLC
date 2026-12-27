import '../styles/FilterToggle.css';

export const FILTER_NAMES = { recent: 'Recent', high: 'High', low: 'Low' };

/** Three native radio buttons that look like toggle buttons. They can be used at any time. */
export default function FilterToggle({ filter, onFilterChange }) {
  return (
    <fieldset className="toggle-group">
      <legend>Show</legend>
      <div className="toggles">
        {Object.entries(FILTER_NAMES).map(([value, name]) => (
          <label key={value} className={value === filter ? 'toggle is-selected' : 'toggle'}>
            <input
              type="radio"
              name="filter"
              value={value}
              checked={value === filter}
              onChange={() => onFilterChange(value)}
              data-testid={`feedback-list-filter-${value}-input`}
            />
            <span>{name}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
