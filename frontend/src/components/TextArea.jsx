import LabelledField from './LabelledField.jsx';

/** A text field of several lines. The props are those of LabelledField, plus readOnly and ref. */
export default function TextArea(props) {
  return <LabelledField {...props} element="textarea" rows={5} />;
}
