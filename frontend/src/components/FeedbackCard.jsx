import { useState } from 'react';
import { cutComment } from '../format/cutComment.js';
import { formatDate } from '../format/formatDate.js';
import '../styles/FeedbackCard.css';

/** One feedback. The product and the comment are plain text; React never reads them as HTML. */
export default function FeedbackCard({ feedback }) {
  const { id, product, rating, comment, created_at: createdAt } = feedback;
  const [isExpanded, setIsExpanded] = useState(false);
  const { text, isCut } = cutComment(comment);
  const commentId = `feedback-comment-${id}`;

  return (
    <article className="card feedback-card">
      <div className="feedback-card-top">
        <p className="feedback-card-product">{product}</p>
        <p className="feedback-card-rating">
          <span aria-hidden="true">{rating} / 5</span>
          <span className="visually-hidden">{rating} out of 5</span>
        </p>
      </div>
      <time dateTime={new Date(createdAt).toISOString()}>{formatDate(createdAt)}</time>
      <p id={commentId} className="feedback-card-comment">
        {isExpanded ? comment : text}
      </p>
      {isCut && (
        <button
          type="button"
          className="button-secondary"
          aria-expanded={isExpanded}
          aria-controls={commentId}
          onClick={() => setIsExpanded(!isExpanded)}
          data-testid="feedback-card-more-button"
        >
          {isExpanded ? 'Show less' : 'Show more'}
        </button>
      )}
    </article>
  );
}
