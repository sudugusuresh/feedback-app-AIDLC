import { WarningIcon } from './Icons.jsx';
import '../styles/FieldMessage.css';

/** The message under a field. The field points to it by id through aria-describedby. */
export default function FieldMessage({ id, message }) {
  return (
    <p id={id} className="field-message">
      <WarningIcon />
      <span>{message}</span>
    </p>
  );
}
