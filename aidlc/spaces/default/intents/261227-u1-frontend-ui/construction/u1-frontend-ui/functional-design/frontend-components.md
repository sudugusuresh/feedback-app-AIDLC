# Frontend Components: u1-frontend-ui

This file gives the structure of the UI: which component owns which state, what each one receives, the field rules and the calls to the APIs. Behaviour over time is in `functional-spec.md`. Each component's visual states, texts and accessibility attributes are in the approved `interaction-spec.md` and are not repeated here.

**Inputs:** `components.md` (FeedbackRules, ApiClient, FeedbackForm, AnalyticsDashboard, AppShell), `unit-of-work.md`, `requirements.md`, `contract-summary.md`, `shared/examples/README.md` and the refined mockups.

## Component hierarchy

```
AppShell                      routes, skip link, tab titles
+-- AppHeader                 app name and the two page links
+-- main
    +-- FeedbackForm          /feedback
    |   +-- StatusBanner
    |   +-- TextField         product, email
    |   +-- RatingInput
    |   +-- TextArea          comment
    |   +-- SubmitButton      with the "Submitting…" status region
    +-- AnalyticsDashboard    /analytics
    |   +-- OverallRatingCard
    |   +-- ProductRatingsTable
    |   +-- FeedbackList
    |       +-- FilterToggle
    |       +-- FeedbackCard  one per feedback
    +-- NotFoundPage          any other address
```

TextField, TextArea and RatingInput share one FieldMessage. The three dashboard sections share one SectionState for loading and failure. FeedbackRules and ApiClient have no screen: the form uses both, and the dashboard uses ApiClient.

## State ownership

| Owner | State | Notes |
|-------|-------|-------|
| FeedbackForm | the four values; messages by field; checked or pristine; sending; banner (kind and text) | The only owner of form state. Fields receive a value, a message and a change handler. |
| AnalyticsDashboard | chosen filter; one state per section: loading, loaded with data, or failed | Empty is derived from the data, not stored. |
| FeedbackCard | expanded or not | Lost when the list reloads, so a filter change collapses every card. |
| AppShell | none | Reads the address from the router. |

No state is shared between pages, so no state library is needed.

## Component inputs

The props tables in `interaction-spec.md` apply as written, with these additions:

| Component | Addition | Why |
|-----------|----------|-----|
| TextField, TextArea | `readOnly` | the fields cannot change while sending |
| RatingInput | `busy` | changes are ignored and `aria-disabled` is set while sending |
| TextField, TextArea, RatingInput, SubmitButton, StatusBanner | a way for the form to focus it | the focus table in "Banner rules" |

## Field rules (FeedbackRules)

Pure functions with no state and no network. For each field the first failing rule gives the only message.

| Field | Rules in order | Message |
|-------|----------------|---------|
| product | blank after trimming | Product is required. |
| | over 100 code points after trimming | Product must be 100 characters or fewer. |
| | contains an email address | Please remove the email address from this field. |
| email | blank after trimming | Email is required. |
| | whole value is not an email address | Enter an email address like name@example.com. |
| | over 254 code points after trimming | Email must be 254 characters or fewer. |
| rating | nothing chosen | Choose a rating from 1 to 5. |
| comment | blank after trimming | Comment is required. |
| | over 1000 code points after trimming | Comment must be 1000 characters or fewer. |
| | contains an email address | Please remove the email address from this field. |

- **Trimming** removes exactly Unicode White_Space plus U+FEFF from both ends. The language's built-in trim is not used, because its set differs (for example U+0085).
- **Email address shape:** one or more of `A-Z a-z 0-9 . _ % + -`, then `@`, then a domain of letters, digits, hyphens and dots with at least one dot, where the part after the last dot is two or more ASCII letters and nothing else. Letters are only A to Z and a to z, with no case folding, so U+017F and U+212A are not letters.
- **Product and comment** fail when any part of the text matches that shape. **Email** must match it from start to end.

### Shared examples

The rule tests load the four files in `shared/examples/` and apply the table in its README:

| File | Fields checked when an example has no `field` | A `reject` must give |
|------|-----------------------------------------------|----------------------|
| `email-in-text.json` | product and comment | the remove-the-email message |
| `length.json` | always names its field | that field's length message |
| `trimming.json` | product and comment | that field's required message |
| `email-format.json` | email | the email format message |

An `accept` must pass every rule of the field. The files are read, never changed or copied.

The frontend's own tests add three email field cases the shared files do not have: `name@company.co-uk` and `a@b.c0mm` are rejected with the email format message, and `name@company.co.uk` is accepted.

## API integration points (ApiClient)

| Call | Request | Results | Used by |
|------|---------|---------|---------|
| submit feedback | `POST {submission}/api/feedback` with `product`, `email`, `comment`, `rating` | success, field errors, could not submit, timeout, not confirmed | FeedbackForm |
| overall rating | `GET {analytics}/api/analytics/overall` | data, could not load, timeout | AnalyticsDashboard |
| product ratings | `GET {analytics}/api/analytics/products` | data, could not load, timeout | AnalyticsDashboard |
| feedback list | `GET {analytics}/api/analytics/feedback?filter=recent`, `high` or `low` | data, could not load, timeout | AnalyticsDashboard |

- `{submission}` and `{analytics}` are the settings `VITE_SUBMISSION_API_URL` and `VITE_ANALYTICS_API_URL`.
- The only request header set is `Content-Type`, on the POST. No credentials are sent.
- The analytics calls accept a cancel signal, for a filter change or leaving the page. A cancelled call returns a separate `cancelled` value, which pages ignore. It is never reported as timeout or could not load, and only the 10-second timer produces timeout. Tests cover both cases.
- ApiClient never throws to a page: every ending is one of the results in the table or, for a call the page cancelled, `cancelled`.

What each analytics result carries to the page:

| Call | Fields kept |
|------|-------------|
| overall rating | `average_rating` (text or none), `total_count` |
| product ratings | `product_key` (list key), `display_name`, `feedback_count`, `average_rating` |
| feedback list | `id` (list key), `product`, `rating`, `comment`, `created_at` |

## Styling

- Plain CSS with the variables in `design-system-mapping.md`. No UI library.
- Two columns from 1024 px. Below that they stack: rating card, product table, feedback list.
- A section that reloads keeps its earlier height, and never less than 120 px, so the page does not jump.

## Accessibility checks

The items marked "Test" in `accessibility-checklist.md` are covered by the component tests, the "Contrast" items by checking each colour pair, and the "Manual" items by the steps in the root README.
