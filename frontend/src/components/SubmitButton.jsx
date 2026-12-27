import '../styles/SubmitButton.css';

/** The form's one main action. While submitting it stays focusable; the form ignores presses. */
export default function SubmitButton({ submitting, ref }) {
  return (
    <button
      ref={ref}
      type="submit"
      className={submitting ? 'button-primary is-busy' : 'button-primary'}
      aria-disabled={submitting || undefined}
      data-testid="feedback-form-submit-button"
    >
      {submitting ? 'Submitting…' : 'Submit feedback'}
    </button>
  );
}
