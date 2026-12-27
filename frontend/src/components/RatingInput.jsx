import FieldMessage from './FieldMessage.jsx';
import '../styles/RatingInput.css';

const RATINGS = [1, 2, 3, 4, 5];
const CAPTIONS = { 1: 'Poor', 5: 'Excellent' };
const MESSAGE_ID = 'rating-message';

/**
 * The rating as five native radio buttons. While busy, changes are ignored and the chosen
 * rating stays. The ref is the chosen radio button, or the first one when none is chosen.
 */
export default function RatingInput({ value, onChange, error, busy = false, ref }) {
  const focusRating = value ?? RATINGS[0];

  return (
    <fieldset
      className={busy ? 'choice-group is-busy' : 'choice-group'}
      aria-describedby={error ? MESSAGE_ID : undefined}
    >
      <legend>Rating</legend>
      <div className="choices">
        {RATINGS.map((rating) => (
          <label key={rating} className={rating === value ? 'choice is-selected' : 'choice'}>
            <input
              ref={rating === focusRating ? ref : undefined}
              type="radio"
              name="rating"
              value={rating}
              checked={rating === value}
              onChange={() => {
                if (!busy) onChange(rating);
              }}
              aria-label={CAPTIONS[rating] && `${rating}, ${CAPTIONS[rating]}`}
              aria-disabled={busy || undefined}
              data-testid={`feedback-form-rating-${rating}-input`}
            />
            <span>{rating}</span>
            {CAPTIONS[rating] && <span className="choice-caption">{CAPTIONS[rating]}</span>}
          </label>
        ))}
      </div>
      {error && <FieldMessage id={MESSAGE_ID} message={error} />}
    </fieldset>
  );
}
