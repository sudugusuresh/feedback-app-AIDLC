import { useLayoutEffect, useRef, useState } from 'react';
import { submitFeedback } from '../api/apiClient.js';
import RatingInput from '../components/RatingInput.jsx';
import StatusBanner from '../components/StatusBanner.jsx';
import SubmitButton from '../components/SubmitButton.jsx';
import TextArea from '../components/TextArea.jsx';
import TextField from '../components/TextField.jsx';
import {
  checkFeedback,
  checkField,
  COMMENT_MAX,
  FIELD_ORDER,
  PRODUCT_MAX,
  trimText,
} from '../rules/feedbackRules.js';
import '../styles/FeedbackForm.css';

const EMPTY_VALUES = { product: '', email: '', rating: null, comment: '' };
const PRODUCT_COUNT_FROM = 80;

const FAILURE_TEXTS = {
  couldNotSubmit: 'Your feedback could not be submitted. Please try again.',
  timeout: 'The server took too long to answer. Please try again.',
  notConfirmed: 'Something went wrong. Your feedback was not confirmed. Please try again.',
};

/**
 * The feedback page. It is pristine (fields are checked only on submit), checked (each field is
 * checked again when it changes) or sending (nothing can change until the result arrives).
 */
export default function FeedbackForm() {
  const [values, setValues] = useState(EMPTY_VALUES);
  const [messages, setMessages] = useState({});
  const [isChecked, setIsChecked] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [banner, setBanner] = useState(null);

  // Set before the screen redraws, so a second submit in the same instant is already ignored.
  const isSendingNow = useRef(false);

  const productRef = useRef(null);
  const emailRef = useRef(null);
  const ratingRef = useRef(null);
  const commentRef = useRef(null);
  const bannerRef = useRef(null);
  const submitRef = useRef(null);

  // The part to focus after the next redraw, because it may not be on the screen yet.
  const nextFocus = useRef(null);
  useLayoutEffect(() => {
    nextFocus.current?.current?.focus();
    nextFocus.current = null;
  });

  /** Shows the messages, focuses the first field that has one, and tells whether any has. */
  function showMessages(newMessages) {
    setMessages(newMessages);
    const firstField = FIELD_ORDER.find((field) => newMessages[field]);
    if (!firstField) return false;

    const refs = { product: productRef, email: emailRef, rating: ratingRef, comment: commentRef };
    nextFocus.current = refs[firstField];
    return true;
  }

  function changeField(field, value) {
    if (isSendingNow.current) return;
    setBanner(null);
    setValues((current) => ({ ...current, [field]: value }));
    if (isChecked) {
      setMessages((current) => ({ ...current, [field]: checkField(field, value) }));
    }
  }

  function showResult(result) {
    if (result.kind === 'fieldErrors') {
      showMessages(result.messages);
      return;
    }
    if (result.kind === 'success') {
      setValues(EMPTY_VALUES);
      setIsChecked(false);
      setBanner({ kind: 'success', message: 'Feedback submitted' });
    } else {
      setBanner({ kind: 'error', message: FAILURE_TEXTS[result.kind] });
    }
    nextFocus.current = bannerRef;
  }

  async function submit(focusWhileSending) {
    if (isSendingNow.current) return;
    setBanner(null);
    setIsChecked(true);
    const hasProblem = showMessages(checkFeedback(values));
    if (hasProblem) return;

    isSendingNow.current = true;
    setIsSending(true);
    nextFocus.current = focusWhileSending;
    const result = await submitFeedback({
      product: trimText(values.product),
      email: trimText(values.email),
      comment: trimText(values.comment),
      rating: values.rating,
    });
    isSendingNow.current = false;
    setIsSending(false);
    showResult(result);
  }

  function handleSubmit(event) {
    // The browser's own submit would put the typed values in the page address.
    event.preventDefault();
    submit(null);
  }

  // "Try again" disappears with its banner, so focus moves to the Submit button.
  const handleRetry = () => submit(submitRef);

  return (
    <div className="feedback-page">
      <h1 id="feedback-heading">Give feedback</h1>
      <p>All fields are required.</p>
      {banner && (
        <StatusBanner
          ref={bannerRef}
          kind={banner.kind}
          message={banner.message}
          onRetry={banner.kind === 'error' ? handleRetry : undefined}
        />
      )}
      <form
        className="feedback-form"
        noValidate
        aria-labelledby="feedback-heading"
        aria-busy={isSending}
        onSubmit={handleSubmit}
        data-testid="feedback-form"
      >
        <TextField
          ref={productRef}
          id="product"
          label="Product"
          value={values.product}
          onChange={(value) => changeField('product', value)}
          error={messages.product}
          maxLength={PRODUCT_MAX}
          showCountFrom={PRODUCT_COUNT_FROM}
          readOnly={isSending}
        />
        <TextField
          ref={emailRef}
          id="email"
          label="Email"
          type="email"
          value={values.email}
          onChange={(value) => changeField('email', value)}
          error={messages.email}
          readOnly={isSending}
        />
        <RatingInput
          ref={ratingRef}
          value={values.rating}
          onChange={(value) => changeField('rating', value)}
          error={messages.rating}
          busy={isSending}
        />
        <TextArea
          ref={commentRef}
          id="comment"
          label="Comment"
          value={values.comment}
          onChange={(value) => changeField('comment', value)}
          error={messages.comment}
          maxLength={COMMENT_MAX}
          readOnly={isSending}
        />
        <SubmitButton ref={submitRef} submitting={isSending} />
      </form>
      {/* Outside the form, because some screen readers stay silent inside a busy element. */}
      <p className="visually-hidden" role="status" data-testid="feedback-form-sending-status">
        {isSending ? 'Submitting…' : ''}
      </p>
    </div>
  );
}
