import { countCharacters } from '../rules/feedbackRules.js';
import FieldMessage from './FieldMessage.jsx';
import '../styles/LabelledField.css';

/**
 * What TextField and TextArea share: the label, the text control, its message and its count.
 * maxLength only feeds the count. It is never put on the control, so nothing is cut silently.
 */
export default function LabelledField({
  element: Control,
  id,
  label,
  value,
  onChange,
  error,
  maxLength,
  showCountFrom = 0,
  ...controlProps
}) {
  const count = countCharacters(value);
  const hasCount = maxLength !== undefined && count >= showCountFrom;
  const messageId = `${id}-message`;
  const countId = `${id}-count`;
  const describedBy = [error && messageId, hasCount && countId].filter(Boolean).join(' ');

  return (
    <div className={error ? 'field is-error' : 'field'}>
      <label htmlFor={id}>{label}</label>
      <Control
        {...controlProps}
        id={id}
        name={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy || undefined}
        data-testid={`feedback-form-${id}-input`}
      />
      {(error || hasCount) && (
        <div className="field-notes">
          {error && <FieldMessage id={messageId} message={error} />}
          {hasCount && (
            <p id={countId} className={count > maxLength ? 'count is-over' : 'count'}>
              {count} / {maxLength}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
