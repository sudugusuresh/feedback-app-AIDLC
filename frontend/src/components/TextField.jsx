import LabelledField from './LabelledField.jsx';

/** A one-line text field. The other props are those of LabelledField, plus readOnly and ref. */
export default function TextField({ type = 'text', ...props }) {
  return (
    <LabelledField
      {...props}
      element="input"
      type={type}
      autoComplete={type === 'email' ? 'email' : undefined}
    />
  );
}
