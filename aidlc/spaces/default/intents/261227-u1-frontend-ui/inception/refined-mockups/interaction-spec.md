# Interaction Specification: Product Feedback Application

**Inputs:** `requirements.md`, `stories.md` (US3.1 to US3.7, D1 to D6), `mockups.md` (M1 to M9, RM1 to RM8).
Component sections follow the component specification template. API field names and endpoint paths are left to Contract Design. This file names only the data each screen needs.

## User flows

```
Flow: Give feedback
Persona: P1 Feedback Giver
Trigger: opens /feedback (or /, which sends them to /feedback)
Steps:
  1. Feedback page (M1) -> types product, email, comment; picks a rating -> counts update as they type
  2. Feedback page -> presses "Submit feedback" -> every field is checked in the browser
  3a. All valid -> request sent, button shows "Submitting..." (M3)
  3b. Some invalid -> messages under those fields, focus on the first one, nothing sent (M2)
  4. API accepts -> "Feedback submitted" banner, form cleared (M4)
Success outcome: banner "Feedback submitted"; the empty form is ready for the next entry
Error paths:
  - API names an invalid field (4xx) -> its message under that field, values kept (M2) -> fix and resubmit
  - API down, 5xx, or no answer within 10 seconds -> error banner with "Try again", values kept (M5) -> Try again (re-checks and sends the current values)
  - Error response that names no form field -> "Something went wrong. Your feedback was not confirmed. Please try again." banner, values kept -> Try again
```

```
Flow: Read the insights
Persona: P2 Insights Viewer
Trigger: opens /analytics
Steps:
  1. Analytics page -> page opens -> three requests start together: overall rating, product ratings, feedback list (Recent)
  2. Each section -> shows "Loading..." until its own answer arrives (M8)
  3. Feedback list -> picks High or Low -> only the list reloads; the last choice wins
  4. Long comment -> presses "Show more" -> the full comment shows; the button becomes "Show less"
Success outcome: rating card, product table and 10 feedback cards (M6), or the empty state (M7)
Error paths:
  - A section's request fails or takes over 10 seconds -> that section's message and "Try again" (M8) -> Try again repeats only that request
```

```
Flow: Move between pages
Persona: P1 and P2
Trigger: header link, or typing an address
Steps:
  1. Any page -> "Give feedback" link -> /feedback
  2. Any page -> "Analytics" link -> /analytics
  3. / -> /feedback, replacing the history entry so Back does not return to /
  4. Unknown address -> "Page not found" (M9) with both links (designer addition, approved by the person)
Success outcome: the chosen page opens with no login (FR5.1)
```

## Field messages

The browser check uses these texts. When the API rejects a field, the page shows the API's own message instead, word for word (FR1.4). Each message is shown directly under its field. Screen readers get the link through `aria-describedby` on the field, so the message is read together with the field's label. Most messages also name the field. The mandated email-in-text message, "Please remove the email address from this field." (FR6.4), is kept exactly as written: its field is identified by where it sits and by that link, not by its wording. Every message says how to fix the problem (FR1.2).

| Field | Problem | Message |
|-------|---------|---------|
| Product | empty or only spaces | Product is required. |
| Product | over 100 characters after trimming | Product must be 100 characters or fewer. |
| Product | contains an email address (FR6.4) | Please remove the email address from this field. |
| Email | empty or only spaces | Email is required. |
| Email | fails the format check (FR6.3) | Enter an email address like name@example.com. |
| Email | over 254 characters | Email must be 254 characters or fewer. |
| Rating | nothing chosen | Choose a rating from 1 to 5. |
| Comment | empty or only spaces | Comment is required. |
| Comment | over 1000 characters after trimming | Comment must be 1000 characters or fewer. |
| Comment | contains an email address (FR6.4) | Please remove the email address from this field. |

- **Rule order:** for each field, the first rule that fails, in the order listed, is the one shown. A field shows one message at a time.
- **Counting:** lengths and counts are in Unicode code points, measured after trimming (D5, FR6.2). Every check uses the shared rules and example list in requirements.md FR6.4. The browser and the API apply the same rules.

## Page messages

| Where | When | Text | Style |
|-------|------|------|-------|
| Feedback page banner | API accepted | Feedback submitted | success, role="status" |
| Feedback page banner | API cannot be reached, or 5xx | Your feedback could not be submitted. Please try again. | error, role="alert", "Try again" button |
| Feedback page banner | no answer within 10 seconds | The server took too long to answer. Please try again. | error, role="alert", "Try again" button |
| Feedback page banner | an error response that names no form field (a 4xx with no field, a 404 or 405 from a wrong API address, or a body not in the standard error shape) | Something went wrong. Your feedback was not confirmed. Please try again. | error, role="alert", "Try again" button |
| Overall rating card | request failed or timed out | Could not load the overall rating. | error, "Try again" button |
| Product table | request failed or timed out | Could not load the product ratings. | error, "Try again" button |
| Feedback list | request failed or timed out | Could not load the feedback list. | error, "Try again" button |
| Any section | waiting for an answer | Loading… | muted text, aria-busy on the section |
| Overall rating card | no data | – / 5, No feedback yet | normal |
| Product table, feedback list | no data | No feedback yet. | normal |

## Timing rules

- **Timeout:** every request from the UI to the APIs is abandoned after 10 seconds and is then treated as an error (D4).
- **While a request runs** (from the moment a valid submit starts until the answer arrives or the 10 seconds pass; set by the person, review R-08):
  - **Submit button:** it has `aria-disabled="true"` and reads "Submitting…". Every submit attempt, whether a click on the button or Enter in a field, is ignored, so only one request is sent (FR1.5, AC3.1.3).
  - **Form:** it has `aria-busy="true"`.
  - **Text fields:** product, email and comment are `readOnly`, so nothing typed can be lost.
  - **Rating:** radio buttons cannot be read-only, so any change to the rating is ignored. The chosen rating stays as it was and is never lost. The radios keep `aria-disabled="true"` for the duration.
  - **Announcement:** a polite live status region next to the button announces "Submitting…", wherever focus is (review R-09).
- **Validation mode:** after a success, the form goes back to checking only on Submit (RM2), so the emptied form shows no messages while the next entry is typed.
- **Filter changes:** the filter control can be used at any time. When a new filter is chosen, the previous request's answer is ignored, even if it arrives later (AC3.5.3).
- **Refresh:** the dashboard has no automatic refresh. Data loads when the page opens, when the filter changes, and when "Try again" is pressed (FR4.6).
## Banner rules (feedback page)

These rules were set by the person (review R-01).

| Banner | Appears when | Goes away when |
|--------|--------------|----------------|
| Success: "Feedback submitted" | The API accepts the feedback | The person types in any field, chooses a rating, or submits again. It never disappears on a timer. |
| Error, any of the three texts | The API cannot be reached, answers with a 5xx, gives no answer within 10 seconds, or sends an error response that names no form field | The person presses Submit or "Try again", or edits any field, including choosing a rating |

- **Try again:** pressing "Try again" checks the current field values again and sends them, exactly like Submit. When a check fails, the field messages show as in M2 and nothing is sent.
- **Errors that name a field:** they never use a banner. The message is shown under that field, and the typed data is kept.
- **Focus** (set by the person, review R-09):

  | After | Focus goes to |
  |-------|---------------|
  | A failed browser check on Submit or "Try again" | The first field with a message |
  | "Try again" is pressed and the check passes | The Submit button, while "Submitting…" is announced |
  | The API rejects one or more fields | The first rejected field, in form order |
  | An error that names no field (unreachable, 5xx, timeout, or no form field named) | The error banner (`tabindex="-1"`) |
  | Success | The success banner (`tabindex="-1"`) |

- **Clearing a field's message:** editing a field clears that field's API message. The browser's own check then takes over, as in RM2.
- **One banner at a time:** a new banner replaces the old one. Submit and "Try again" clear the banner before they check the fields, so a banner and field messages are never shown together.
- **Motion:** there are no animations beyond colour changes on hover and focus. If any motion is added later, `prefers-reduced-motion` turns it off.

## Components

### AppHeader

| Field | Value |
|---|---|
| Component | AppHeader |
| Description | App name and the links to both pages, on every page |
| Category | navigation |

#### States

| State | Description | Trigger |
|---|---|---|
| default | App name on the left; "Give feedback" and "Analytics" links on the right | page load |
| hover | The link text is underlined | mouseover |
| focus | A 2-pixel focus ring around the link | Tab |
| current | The link for the current page is bold, underlined and has `aria-current="page"` | route matches |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | Reads the current address from the router; takes no props |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| below 1024px (zoom support; phones not tested) | The links wrap under the app name when space runs out |
| 1024px and wider (designed and tested) | One row. Content is centred, at most 1200 pixels wide |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `<header>`, with the links inside `<nav aria-label="Main">` |
| Keyboard interaction | Tab moves to each link; Enter follows it |
| Label / aria-label | Visible link text |
| Contrast ratio | WCAG AA (4.5:1 text, 3:1 focus ring) |
| Screen reader | "Main navigation", then each link; the current one is read as "current page" |
| Focus management | A "Skip to main content" link is the first thing Tab reaches; it moves focus to `<main>` |

#### Usage Example

```
<AppHeader />
```

### TextField and TextArea (with CharacterCount)

| Field | Value |
|---|---|
| Component | TextField (product, email) and TextArea (comment) |
| Description | A labelled text input with its message and an optional count |
| Category | input |

#### States

| State | Description | Trigger |
|---|---|---|
| default | Label above, empty field | page load |
| hover | Border darkens | mouseover |
| focus | 2-pixel focus ring | Tab / click |
| read-only | `readOnly`, slightly greyed; the text cannot change | a request is running |
| error | Red border, then a warning icon and message under the field; `aria-invalid="true"` | failed check |
| over-limit | The count turns to error colour and the text reads, for example, "1003 / 1000" | count above limit |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| id | string | yes | — | Links the label, the message and the count |
| label | string | yes | — | Visible label: "Product", "Email", "Comment" |
| value | string | yes | — | Current text |
| onChange | function | yes | — | Called on every change |
| error | string | no | — | Message to show; none means valid |
| maxLength | number | no | — | Limit in code points; used for the count only, never for `maxlength` |
| showCountFrom | number | no | 0 | Show the count once this many characters are typed (product: 80; comment: 0) |
| type | string | no | "text" | "email" for the email field, with `autocomplete="email"` |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| below 1024px (zoom support; phones not tested) | Full width of the form |
| 1024px and wider (designed and tested) | Form column at most 640 pixels wide |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Native `<input>` / `<textarea>` with `<label for>` |
| Keyboard interaction | Standard text entry |
| Label / aria-label | Visible label above the field; `aria-describedby` points to the message and the count |
| Contrast ratio | WCAG AA; field border at least 3:1 against the background |
| Screen reader | Reads the label, then the message when there is one; `aria-invalid` when in error |
| Focus management | After a failed browser check, focus goes to the first field with a message; after an API rejection, to the first rejected field (see "Banner rules", Focus) |

The form has `noValidate`, so the browser's own pop-up messages never replace these messages.

#### Usage Example

```
<TextArea id="comment" label="Comment" value={comment} onChange={setComment}
          error={errors.comment} maxLength={1000} />
```

### RatingInput

| Field | Value |
|---|---|
| Component | RatingInput |
| Description | Five radio buttons, 1 to 5, with "Poor" and "Excellent" captions (RM1) |
| Category | input |

#### States

| State | Description | Trigger |
|---|---|---|
| default | Nothing chosen | page load, after success |
| hover | The option's ring darkens | mouseover |
| focus | Focus ring around the focused option | Tab / arrow keys |
| selected | Filled dot | click / Space / arrow keys |
| busy | Slightly greyed, `aria-disabled="true"`; changes are ignored and the chosen rating is kept | a request is running |
| error | Warning icon and "Choose a rating from 1 to 5." under the group | Submit with nothing chosen |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| value | number or null | yes | null | Chosen rating, a whole number 1 to 5 |
| onChange | function | yes | — | Called with the chosen number |
| error | string | no | — | Message to show |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| below 1024px (zoom support; phones not tested) | The row may wrap |
| 1024px and wider (designed and tested) | One row; each option's click area at least 44 × 44 pixels |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `<fieldset>` with `<legend>Rating</legend>`; native `<input type="radio">` |
| Keyboard interaction | Tab enters the group; arrow keys move and choose; Space chooses |
| Label / aria-label | Visible labels "1" to "5"; option 1 is announced as "1, Poor" and option 5 as "5, Excellent" |
| Contrast ratio | WCAG AA; radio ring at least 3:1 |
| Screen reader | "Rating, group", then each option; the message is linked with `aria-describedby` |
| Focus management | Focus goes here after a failed check or an API rejection when it is the first invalid field |

The value is sent as a JSON whole number (D6), never as text.

#### Usage Example

```
<RatingInput value={rating} onChange={setRating} error={errors.rating} />
```

### SubmitButton

| Field | Value |
|---|---|
| Component | SubmitButton |
| Description | The form's one primary action |
| Category | input |

#### States

| State | Description | Trigger |
|---|---|---|
| default | "Submit feedback" | page load |
| hover | Darker fill | mouseover |
| focus | Focus ring | Tab |
| busy | "Submitting…", greyed, `aria-disabled="true"` (it stays focusable); clicks and Enter are ignored | valid submit in progress |
| loading | Same as disabled | request pending, up to 10 seconds |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| submitting | boolean | yes | false | Switches the label and disables the button |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| 1024px and wider (designed and tested) | Left-aligned under the form; at least 44 pixels high |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Native `<button type="submit">` |
| Keyboard interaction | Enter in any text field (except the comment) or Enter / Space on the button |
| Label / aria-label | Visible text |
| Contrast ratio | WCAG AA, 4.5:1 for the label on its fill |
| Screen reader | "Submit feedback, button"; while busy, the live status region announces "Submitting…" wherever focus is |
| Focus management | Focus stays on the button while it is busy; after "Try again", focus moves here |

#### Usage Example

```
<SubmitButton submitting={isSubmitting} />
```

### StatusBanner

| Field | Value |
|---|---|
| Component | StatusBanner |
| Description | The page-level success or error message above the form (M4, M5) |
| Category | feedback |

#### States

| State | Description | Trigger |
|---|---|---|
| hidden | Nothing shown | page load; any rule in "Banner rules" that makes a banner go away |
| success | Green border and tint, check icon, "Feedback submitted" | API accepted |
| error | Red border and tint, warning icon, message and "Try again" | unreachable, 5xx, timeout, or an error response that names no form field |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| kind | "success" or "error" | yes | — | Look and role |
| message | string | yes | — | Text from the page messages table |
| onRetry | function | no | — | Shows "Try again" when given |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| 1024px and wider (designed and tested) | Same width as the form |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | success: `role="status"`; error: `role="alert"` |
| Keyboard interaction | "Try again" is a native button |
| Label / aria-label | The visible text; the icon is decorative (`aria-hidden="true"`) |
| Contrast ratio | WCAG AA; the meaning is carried by the text and icon, not colour (NFR7) |
| Screen reader | The message is announced when it appears |
| Focus management | Success: focus moves to the banner (`tabindex="-1"`). An error that names no field: focus moves to the banner (`tabindex="-1"`), and "Try again" is the next Tab stop. After "Try again" is pressed, focus moves to the Submit button |

#### Usage Example

```
<StatusBanner kind="error" message={text} onRetry={submitAgain} />
```

### OverallRatingCard

| Field | Value |
|---|---|
| Component | OverallRatingCard |
| Description | Overall average and total count across all products (FR4.2) |
| Category | display |

#### States

| State | Description | Trigger |
|---|---|---|
| loading | "Loading…" | request pending |
| populated | "3.8 / 5", "from 37 feedbacks" | data received |
| empty | "– / 5", "No feedback yet" | count is 0 |
| error | "Could not load the overall rating." with "Try again" | failed or timed out |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| state | object | yes | — | { status, average, count, error } from the page's data hook |
| onRetry | function | yes | — | Repeats only this request |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| 1024px and wider (designed and tested) | Full content width, above the two columns |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `<section aria-labelledby>` with an `<h2>` "Overall rating" |
| Keyboard interaction | Only "Try again" is focusable |
| Label / aria-label | The average reads as "3.8 out of 5" through visually hidden text |
| Contrast ratio | WCAG AA |
| Screen reader | `aria-busy="true"` while loading; errors use `role="alert"` |
| Focus management | Unchanged on load; after "Try again", focus stays in the section |

The average is shown exactly as the API rounds it, always with one decimal (D1). The UI never rounds again.

#### Usage Example

```
<OverallRatingCard state={overall} onRetry={reloadOverall} />
```

### ProductRatingsTable

| Field | Value |
|---|---|
| Component | ProductRatingsTable |
| Description | Product, feedback count and average per product (FR4.1) |
| Category | display |

#### States

| State | Description | Trigger |
|---|---|---|
| loading | Headings plus "Loading…" | request pending |
| populated | One row per product, in API order | data received |
| empty | Headings plus one row "No feedback yet." | empty list |
| error | "Could not load the product ratings." with "Try again" | failed or timed out |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| state | object | yes | — | { status, rows, error } |
| onRetry | function | yes | — | Repeats only this request |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| below 1024px (zoom support; phones not tested) | Stacks above the feedback list at full width |
| 1024px and wider (designed and tested) | Left column, about 45% wide |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Native `<table>` with `<caption>Ratings by product</caption>` and `<th scope="col">` |
| Keyboard interaction | Not interactive, except "Try again" |
| Label / aria-label | The caption |
| Contrast ratio | WCAG AA |
| Screen reader | Read as a table, with column headings announced |
| Focus management | None |

Product names are rendered as React text, never as HTML (NFR3, AC3.4.4).

#### Usage Example

```
<ProductRatingsTable state={products} onRetry={reloadProducts} />
```

### FeedbackList with FilterToggle and FeedbackCard

| Field | Value |
|---|---|
| Component | FeedbackList (with FilterToggle and FeedbackCard) |
| Description | Up to 10 feedbacks for the chosen filter (FR4.3) |
| Category | display / input |

#### States

| State | Description | Trigger |
|---|---|---|
| loading | Filter usable; "Loading…" in the list area | page load or filter change |
| populated | Up to 10 cards | data received |
| empty | "No feedback yet." with a link to the feedback page | empty list |
| error | "Could not load the feedback list." with "Try again" | failed or timed out |
| collapsed | Comment over 200 characters is cut with "…" and "Show more" | populated |
| expanded | Full comment, with "Show less" | "Show more" pressed |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| filter | "recent", "high" or "low" | yes | "recent" | Chosen filter |
| onFilterChange | function | yes | — | Starts a new request; older answers are ignored |
| state | object | yes | — | { status, items, error } |
| onRetry | function | yes | — | Repeats the request for the current filter |

#### Cutting rules

- A comment of 200 code points or fewer is shown in full, with no button.
- A longer comment is cut at 200 code points, back to the last space when there is one within those 200, and "…" is added.
- Expanding a comment changes only that card. Changing the filter collapses every card again.
- Line breaks typed in the comment are kept (`white-space: pre-line`). The cut counts each line break as one character.
- Very long words, such as a pasted link, wrap inside the card (`overflow-wrap: anywhere`), in both the card and the product table, so nothing widens its column.

#### Date

- The date is shown in the browser's local time zone as day, short month, year and 24-hour time: "24 Dec 2026, 14:05" (NFR8).
- The full time with seconds is set in the `<time datetime>` attribute.

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| below 1024px (zoom support; phones not tested) | Stacks under the product table at full width |
| 1024px and wider (designed and tested) | Right column, about 55% wide |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | FilterToggle: `<fieldset>` with legend "Show" and three native radio buttons styled as toggle buttons. The list is a `<ul>`, and each card is an `<li>` containing an `<article>` |
| Keyboard interaction | Arrow keys move between Recent, High and Low and choose; "Show more" is a native button that Enter or Space toggles |
| Label / aria-label | The rating reads as "4 out of 5"; "Show more" has `aria-expanded` and `aria-controls` pointing to its comment |
| Contrast ratio | WCAG AA. The selected toggle button is shown with a filled background and bold text, not colour alone |
| Screen reader | `aria-live="polite"` on the list region announces the number actually shown after each load: "Showing 4 feedbacks, High", "Showing 1 feedback, Recent", or "No feedback yet". A failed load is announced through the section's `role="alert"` message |
| Focus management | Focus stays on the filter during a reload. "Show more" keeps focus on the button |

Comments and product names are rendered as React text, never as HTML (NFR3, AC3.5.4). No email field is read or shown (FR4.5, AC3.4.3).

#### Usage Example

```
<FeedbackList filter={filter} onFilterChange={setFilter} state={list} onRetry={reloadList} />
```

### NotFoundPage

| Field | Value |
|---|---|
| Component | NotFoundPage |
| Description | Shown for any address other than `/`, `/feedback` and `/analytics` (M9) |
| Category | feedback |

It shows the heading "Page not found", the line "There is no page at this address.", and links to both pages. The tab title is "Page not found - Product Feedback".

## Page titles and headings

| Address | Tab title | h1 | h2 |
|---------|-----------|----|----|
| `/feedback` | Give feedback - Product Feedback | Give feedback | — |
| `/analytics` | Feedback analytics - Product Feedback | Feedback analytics | Overall rating; Ratings by product; Feedback |
| other | Page not found - Product Feedback | Page not found | — |
