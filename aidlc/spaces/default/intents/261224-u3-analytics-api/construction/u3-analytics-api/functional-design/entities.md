# Entities: u3-analytics-api (Feedback Analytics API)

**Inputs:** `unit-of-work.md` (U3), `unit-of-work-story-map.md` (U3 rows), `stories.md` (US1.1, US1.3, US2.1 to US2.4, US4.1, D1 to D6), `requirements.md` (FR3, FR6.1, NFR3, NFR8, NFR9), `components.md` (FeedbackAnalytics and its read models), `contract-summary.md` (C2, C3, C5), and the answers in `functional-design-questions.md` (Q1 = A, Q2 = B, Q3 = B, Q4 = A, plus the person's instructions recorded there).

This unit stores nothing. Its only stored input is the `feedback` table, which the submission unit (U2) owns and writes (C3). Every other entity below is computed on each request and never kept.

```yaml
entities:
  - name: StoredFeedback
    kind: read-only view of one row of the shared feedback table (owned by U2, C3)
    description: >
      The columns this unit reads from one stored feedback. The table also holds an email column;
      this unit never reads it (BR4.1), so it is not an attribute here.
    owned_by: u2-submission-api (FeedbackSubmission)
    attributes:
      - {name: id, type: whole number, required: true, unique: true, constraints: "grows in saving order; the final tie-break for equal created_at (D3)"}
      - {name: product, type: text, required: true, max: 100 code points, constraints: "as typed by the giver, trimmed at the ends by U2"}
      - {name: product_key, type: text, required: true, max: 300 characters, constraints: "built only by U2 (FR6.1); compared byte for byte"}
      - {name: rating, type: whole number, required: true, min: 1, max: 5, constraints: "guaranteed 1 to 5 by the table's check (Q4 default: stored rows are trusted)"}
      - {name: comment, type: text, required: true, max: 1000 code points}
      - {name: created_at, type: instant, required: true, constraints: "stored as UTC with microsecond precision, set by U2"}
    constraints:
      - "Read only: this unit never creates, changes or deletes a row (FR3.7, BR5.1)."
    relationships:
      - {to: ProductRating, cardinality: "many StoredFeedback to one ProductRating", direction: "StoredFeedback is grouped into ProductRating by product_key"}
      - {to: FeedbackListItem, cardinality: "one to zero-or-one", direction: "a StoredFeedback becomes a FeedbackListItem when it is among the 10 selected"}
      - {to: OverallRating, cardinality: "all StoredFeedback to one OverallRating", direction: "every row contributes"}

  - name: ProductRating
    kind: derived read model (computed per request, never stored)
    description: One entry of the product-wise ratings (FR3.1, US2.1).
    attributes:
      - {name: product_key, type: text, required: true, unique: true, constraints: "the group key, exactly as stored"}
      - {name: display_name, type: text, required: true, constraints: "the product of the group's most recent StoredFeedback (BR1.3)"}
      - {name: feedback_count, type: whole number, required: true, min: 1}
      - {name: average_rating, type: one-decimal text, required: true, allowed_values: "1.0 to 5.0", constraints: "BR3.1"}
    constraints:
      - "Exactly one ProductRating per distinct product_key (BR1.1)."
      - "Carries no email and no other attribute (BR4.1)."
    relationships:
      - {to: StoredFeedback, cardinality: "one to one-or-more", direction: "derived from every row sharing its product_key"}

  - name: ProductRatingList
    kind: derived read model
    description: The whole answer of the product ratings endpoint.
    attributes:
      - {name: products, type: ordered list of ProductRating, required: true, constraints: "may be empty (FR3.5); no cap (Q4 default); order by BR1.4"}

  - name: OverallRating
    kind: value (no identity), computed per request
    description: The overall rating across every stored feedback (FR3.2, US2.2).
    attributes:
      - {name: average_rating, type: one-decimal text, required: false, allowed_values: "1.0 to 5.0, or null", default: "null when there is no feedback", constraints: "BR2.1, BR3.1"}
      - {name: total_count, type: whole number, required: true, min: 0, default: 0}
    constraints:
      - "average_rating is null exactly when total_count is 0 (FR3.5)."

  - name: FeedbackFilter
    kind: value
    description: Which list of feedbacks is asked for (FR3.3, FR3.6).
    attributes:
      - {name: value, type: text, required: true, allowed_values: [recent, high, low], default: recent, constraints: "lower case only; BR2.2"}

  - name: FeedbackListItem
    kind: derived read model (one StoredFeedback without its email)
    description: One entry of the filtered feedback list (FR3.3, US2.3).
    attributes:
      - {name: id, type: whole number, required: true, unique: true}
      - {name: product, type: text, required: true, constraints: "exactly as stored (BR4.2)"}
      - {name: rating, type: whole number, required: true, min: 1, max: 5}
      - {name: comment, type: text, required: true, constraints: "exactly as stored (BR4.2)"}
      - {name: created_at, type: instant as text, required: true, constraints: "ISO 8601 UTC with Z, trailing fractional zeros dropped (BR3.2)"}
    constraints:
      - "Carries no email and no other attribute (BR4.1)."

  - name: FeedbackList
    kind: derived read model
    description: The whole answer of the feedback list endpoint.
    attributes:
      - {name: filter, type: FeedbackFilter, required: true, constraints: "the filter actually applied"}
      - {name: items, type: ordered list of FeedbackListItem, required: true, max: 10, constraints: "may be empty (FR3.5); order by BR2.3"}

  - name: ErrorAnswer
    kind: value (the standard error shape, C5)
    description: The body of every 4xx and 5xx answer (NFR9).
    attributes:
      - {name: message, type: text, required: true, constraints: "one human-readable sentence; never internal details (BR5.6)"}
      - {name: errors, type: list, required: true, max: 0, constraints: "always empty for this unit, which takes no form fields"}
```

## Summary

| Entity | What it is | Kept? |
|--------|-----------|-------|
| StoredFeedback | One row of U2's `feedback` table, as this unit reads it (no email) | Stored by U2; read only here |
| ProductRating / ProductRatingList | One entry per product group, and the ordered list of them | Computed per request |
| OverallRating | Mean of every rating plus the total count | Computed per request |
| FeedbackFilter | `recent`, `high` or `low` | Request value |
| FeedbackListItem / FeedbackList | Up to 10 feedbacks without email, and the filter applied | Computed per request |
| ErrorAnswer | The standard error shape, always with empty `errors` | Answer value |

Nothing here has a lifecycle of its own: the unit changes no data, so no entity changes state. Ordered behaviour lives in `functional-spec.md`; decision logic in `rules.md`.
