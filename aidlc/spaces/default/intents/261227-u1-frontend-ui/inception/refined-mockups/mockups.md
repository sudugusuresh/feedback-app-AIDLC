# Refined Mockups: Product Feedback Application

**Inputs:** `requirements.md` (FR1, FR4, FR5, FR6, NFR7, NFR8), `stories.md` (US3.1 to US3.7, US4.1, decisions D1 to D6), `team-practices.md` (React in JavaScript, no UI library named), and the answers in `refined-mockups-questions.md` (Q1 to Q8).
**No rough mockups:** the classic plan has no Ideation phase, so these screens are designed directly from the requirements and stories.

## Design decisions from this stage

| # | Decision | Source |
|---|----------|--------|
| RM1 | The rating is five radio buttons in a row, labelled 1 to 5, with "Poor" under 1 and "Excellent" under 5. | Q1 = A |
| RM2 | The form checks every field when Submit is pressed. After that first attempt, each field is checked again as it changes, so a message disappears as soon as it is fixed. The comment shows a live character count. | Q2 = A |
| RM2a | The product field also shows a character count, from 80 characters. | designer addition, approved by the person (review R-02) |
| RM3 | "Feedback submitted" appears in a banner above the form. The banner stays until the person types in a field, chooses a rating, or submits again. | Q3 = A; rating rule from the person (review R-01) |
| RM3a | Failure and retry rules on the form (details in `interaction-spec.md`, "Banner rules"): <br>- The error banner goes away when the person presses Submit or "Try again", or edits any field. <br>- "Try again" checks the current field values again and sends them, exactly like Submit. <br>- An error response that names no field shows "Something went wrong. Your feedback was not confirmed. Please try again." and keeps the typed data. <br>- While a request runs, all fields are read-only and Submit is disabled. | the person (review R-01) |
| RM4 | The dashboard has the overall rating card across the top. Below it are two columns: the product table on the left and the feedback list on the right. The filter is three toggle buttons. | Q4 = B |
| RM5 | Each feedback is a card. A comment longer than 200 characters is cut and gets a "Show more" button. | Q5 = B |
| RM6 | Desktop and laptop screens of 1024 pixels and wider are the design target, at WCAG 2.1 level AA. | Q6 = B |
| RM7 | Styling is plain CSS with shared CSS variables. No UI library is used. | Q7 = A |
| RM8 | The form is at `/feedback` and the dashboard at `/analytics`. The address `/` sends people to `/feedback`, replacing the history entry so Back does not get stuck. | Q8 = B |
| RM8a | Any other address shows "Page not found" (M9). | designer addition, approved by the person (review R-02) |

**Screen-size rule (used in every file of this stage):** designed and tested for screens 1024 px and wider. Below 1024 px the columns stack into one to support zoom (WCAG 2.1 success criterion 1.4.10, Reflow). Phones are not tested.

## Screen inventory

| Screen | Address | Stories | States drawn |
|--------|---------|---------|--------------|
| Feedback page | `/feedback` (`/` sends people here) | US3.1, US3.2, US3.3, US3.7 | default (M1), field messages (M2), submitting (M3), success (M4), failed or timed out (M5) |
| Analytics page | `/analytics` | US3.4, US3.5, US3.6, US3.7 | loaded (M6), empty (M7), mixed loading, error and loaded (M8) |
| Page not found | any other address | none: an approved addition (RM8a) | single state (M9) |

Both pages share one header. It shows the app name "Product Feedback" and two links, "Give feedback" and "Analytics". In the drawings, square brackets and a double underline mark the current page. The real page marks it with bold text and an underline, not by colour alone, and sets `aria-current="page"`.

## How to read the drawings

- `[ Label ]` is a button. `( )` is a radio button that is not chosen, and `(o)` is a chosen one. `[Recent]` is a selected toggle button, and `( High )` is one that is not selected.
- `(!)` stands for the warning icon and `[ok]` for the check icon. The real page uses icons, and every message also has text.
- The drawings use plain ASCII. In the real UI the empty overall rating is shown as "–" (an en dash), the cut-off mark is "…", and dates follow the format shown.
- The example data is made up for illustration.

## Feedback page

### M1. Feedback page, default (US3.1, AC3.1.1)
```
+------------------------------------------------------------------------------+
| Product Feedback                          [Give feedback]   Analytics        |
|                                            =============                     |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Give feedback                                                                |
| All fields are required.                                                     |
|                                                                              |
| Product                                                                      |
| +------------------------------------------------------------+               |
| |                                                            |               |
| +------------------------------------------------------------+               |
|                                                                              |
| Email                                                                        |
| +------------------------------------------------------------+               |
| |                                                            |               |
| +------------------------------------------------------------+               |
|                                                                              |
| Rating                                                                       |
|   ( ) 1      ( ) 2      ( ) 3      ( ) 4      ( ) 5                          |
|   Poor                                        Excellent                      |
|                                                                              |
| Comment                                                                      |
| +------------------------------------------------------------+               |
| |                                                            |               |
| |                                                            |               |
| |                                                            |               |
| +------------------------------------------------------------+               |
|                                                      0 / 1000                |
|                                                                              |
| [ Submit feedback ]                                                          |
|                                                                              |
+------------------------------------------------------------------------------+
```

- The form is one column, at most 640 pixels wide, aligned with the page heading. Each label sits above its field (NFR7).
- The product field shows its count ("0 / 100") only once 80 or more characters are typed, so it stays quiet for normal names. The comment count is always shown.
- Counts are in Unicode code points, so one emoji counts as 1 (D5). A count over the limit turns into the error style and stays that way until the text is shortened.
- The fields have no `maxlength`. People can type or paste past the limit and are told so, instead of having their text cut silently.

### M2. Feedback page, field messages after Submit (US3.2, AC3.2.1 to AC3.2.3)
```
+------------------------------------------------------------------------------+
| Product Feedback                          [Give feedback]   Analytics        |
|                                            =============                     |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Give feedback                                                                |
| All fields are required.                                                     |
|                                                                              |
| Product                                                                      |
| +------------------------------------------------------------+               |
| | Phone X, mail me at ravi@example.com                       |               |
| +------------------------------------------------------------+               |
| (!) Please remove the email address from this field.                         |
|                                                                              |
| Email                                                                        |
| +------------------------------------------------------------+               |
| | bob@                                                       |               |
| +------------------------------------------------------------+               |
| (!) Enter an email address like name@example.com.                            |
|                                                                              |
| Rating                                                                       |
|   ( ) 1      ( ) 2      ( ) 3      ( ) 4      ( ) 5                          |
|   Poor                                        Excellent                      |
| (!) Choose a rating from 1 to 5.                                             |
|                                                                              |
| Comment                                                                      |
| +------------------------------------------------------------+               |
| |                                                            |               |
| +------------------------------------------------------------+               |
| (!) Comment is required.                              0 / 1000               |
|                                                                              |
| [ Submit feedback ]                                                          |
|                                                                              |
| Focus moves to Product, the first field with a message. Nothing is sent.     |
+------------------------------------------------------------------------------+
```

- Each message sits directly under its field, with the warning icon, red text and a red field border. The text alone says what is wrong (NFR7, AC3.2.4).
- The message texts are listed in `interaction-spec.md`, section "Field messages". The email-in-text message is exactly "Please remove the email address from this field." (FR6.4).
- When the API rejects a field (AC3.3.2, AC3.3.4), its message is shown in the same place, word for word as the API sent it.

### M3. Feedback page, submitting (AC3.1.3)
```
+------------------------------------------------------------------------------+
| Product Feedback                          [Give feedback]   Analytics        |
|                                            =============                     |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Give feedback                                                                |
|                                                                              |
| Product        [ Phone X                                    ]                |
| Email          [ ravi@example.com                           ]                |
| Rating         ( ) 1  ( ) 2  ( ) 3  (o) 4  ( ) 5                             |
| Comment        [ Battery lasts all day.                     ]                |
|                                                     22 / 1000                |
|                                                                              |
| [ Submitting... ]   (fields read-only, button disabled, up to 10 seconds)    |
|                                                                              |
+------------------------------------------------------------------------------+
```

- This drawing is compressed: in M3 to M5 the labels are drawn beside the fields only to save space. The layout is the same as in M1, with each label above its field.
- While the request is under way, until the answer arrives or the 10 seconds pass (RM3a):
  - **Submit button:** it reads "Submitting…" and has `aria-disabled="true"`.
  - **No second request:** clicks and Enter are ignored, so only one request is sent.
  - **Form:** it has `aria-busy="true"`.
  - **Text fields:** product, email and comment are read-only, so nothing typed can be lost.
  - **Rating:** radio buttons cannot be read-only, so a change to the rating is ignored and the chosen rating stays as it was.
  - **Announcement:** a live status region announces "Submitting…", wherever focus is.

### M4. Feedback page, success: form cleared (AC3.1.2)
```
+------------------------------------------------------------------------------+
| Product Feedback                          [Give feedback]   Analytics        |
|                                            =============                     |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Give feedback                                                                |
|                                                                              |
| +------------------------------------------------------------------------+   |
| | [ok] Feedback submitted                                                |   |
| +------------------------------------------------------------------------+   |
|   (green border and tint, check icon, role=status; stays until the person    |
|    types, chooses a rating, or submits again)                                |
|                                                                              |
| Product        [                                            ]                |
| Email          [                                            ]                |
| Rating         ( ) 1  ( ) 2  ( ) 3  ( ) 4  ( ) 5                             |
| Comment        [                                            ]                |
|                                                      0 / 1000                |
| [ Submit feedback ]                                                          |
+------------------------------------------------------------------------------+
```

- The banner text is exactly "Feedback submitted" (FR1.3). It is announced to screen readers, and focus moves to the banner so keyboard users hear it.
- All four fields are cleared and every field message is removed. The form goes back to checking only on Submit, as in M1, so the empty form shows no messages while the next entry is typed.

### M5. Feedback page, submission failed or timed out (US3.3)
```
+------------------------------------------------------------------------------+
| Product Feedback                          [Give feedback]   Analytics        |
|                                            =============                     |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Give feedback                                                                |
|                                                                              |
| +------------------------------------------------------------------------+   |
| | (!) Your feedback could not be submitted. Please try again.            |   |
| |                                                        [ Try again ]   |   |
| +------------------------------------------------------------------------+   |
|   (red border and tint, warning icon, role=alert)                            |
|                                                                              |
| Product        [ Phone X                                    ]                |
| Email          [ ravi@example.com                           ]                |
| Rating         ( ) 1  ( ) 2  ( ) 3  (o) 4  ( ) 5                             |
| Comment        [ Battery lasts all day.                     ]                |
|                                                     22 / 1000                |
| [ Submit feedback ]                                                          |
|                                                                              |
| Everything typed is kept. Timeout text: The server took too long to answer.  |
| Please try again.                                                            |
+------------------------------------------------------------------------------+
```

- This banner covers three cases: the API cannot be reached, the API answered with a 5xx error, or the request timed out after 10 seconds (AC3.3.1, AC3.3.3, AC3.3.5, D4). The timeout has its own text, shown in the note at the bottom of M5.
- An error response that names no field shows a third text: "Something went wrong. Your feedback was not confirmed. Please try again." This covers any response that is not a success and does not name a form field: a 4xx with no field, a 404 or 405 from a wrong API address, or a body that is not the standard error shape. The typed data is kept.
- "Try again" checks the current field values again and sends them, exactly like Submit. Requirements A9 records that a retry after a late success can save the feedback twice; this is accepted for version 1.
- The error banner goes away when the person presses Submit or "Try again", or edits any field, including choosing a rating.
- When the API rejects a field, it is not this banner: the message is shown under that field, as in M2.

## Analytics page

### M6. Analytics page, data loaded (US3.4, US3.5)
```
+------------------------------------------------------------------------------+
| Product Feedback                            Give feedback   [Analytics]      |
|                                                             ===========      |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Feedback analytics                                                           |
|                                                                              |
| +------------------------------------------------------------------------+   |
| | Overall rating      3.8 / 5      from 37 feedbacks                     |   |
| +------------------------------------------------------------------------+   |
|                                                                              |
| +----------------------------------+  +-----------------------------------+  |
| | Ratings by product               |  | Feedback                          |  |
| |                                  |  | Show: [Recent] ( High ) ( Low )   |  |
| | Product      Feedbacks  Average  |  |                                   |  |
| | ------------ ---------  -------  |  | Phone X                   4 / 5   |  |
| | Phone X             12      4.5  |  | 24 Dec 2026, 14:05                |  |
| | Earbuds Mini        10      2.9  |  | Battery lasts all day and the     |  |
| | Laptop Pro           9      3.8  |  | screen is bright enough outside...|  |
| | Smart Watch          6      4.0  |  | [ Show more ]                     |  |
| |                                  |  | --------------------------------- |  |
| |                                  |  | Earbuds Mini              2 / 5   |  |
| |                                  |  | 24 Dec 2026, 13:40                |  |
| |                                  |  | Left bud stopped charging.        |  |
| |                                  |  | --------------------------------- |  |
| |                                  |  | ... up to 10 cards                |  |
| +----------------------------------+  +-----------------------------------+  |
+------------------------------------------------------------------------------+
```

- **Overall rating card (FR4.2):** shows the average with one decimal, followed by "/ 5", and the total count, for example "3.8 / 5" and "from 37 feedbacks" (D1). A count of 1 reads "from 1 feedback".
- **Sample data checks out:** the made-up rows add up. The rating totals are 54 for Phone X, 29 for Earbuds Mini, 34 for Laptop Pro and 24 for Smart Watch. Those make 141 over 37 feedbacks, which is 3.81 and is shown as 3.8 (D1).
- **Product table (FR4.1, US3.4):** the columns are Product, Feedbacks and Average. Rows appear in the order the API returns them, which is highest feedback count first (FR3.1, AC2.1.3). The numbers are right-aligned and the average always has one decimal ("4.0", AC3.4.2). Long product names wrap.
- **Columns:** the product table takes about 45% of the width and the feedback list about 55%. The content is centred, with a maximum width of 1200 pixels.
- **Feedback list (FR4.3, US3.5):** "Recent" is selected when the page opens. Each card shows:
  - the product, and the rating as "4 / 5";
  - the date in the browser's local time, as "24 Dec 2026, 14:05" (NFR8);
  - the comment, keeping its line breaks. A very long word, such as a pasted link, wraps inside the card instead of widening it. A comment over 200 characters is cut and gets a "Show more" button (RM5).
- **Screen reader announcement:** after the list loads, screen readers hear the number actually shown, for example "Showing 4 feedbacks, High" (R-06).
- **No email (FR4.5):** no email appears anywhere on the page.
- **Plain text (NFR3):** every product name and comment is shown as plain text (AC3.4.4, AC3.5.4).

### M7. Analytics page, no data (AC3.6.1)
```
+------------------------------------------------------------------------------+
| Product Feedback                            Give feedback   [Analytics]      |
|                                                             ===========      |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Feedback analytics                                                           |
|                                                                              |
| +------------------------------------------------------------------------+   |
| | Overall rating      - / 5        No feedback yet                       |   |
| +------------------------------------------------------------------------+   |
|                                                                              |
| +----------------------------------+  +-----------------------------------+  |
| | Ratings by product               |  | Feedback                          |  |
| |                                  |  | Show: [Recent] ( High ) ( Low )   |  |
| | Product      Feedbacks  Average  |  |                                   |  |
| | ------------ ---------  -------  |  | No feedback yet.                  |  |
| | No feedback yet.                 |  | [ Give feedback ] (link)          |  |
| +----------------------------------+  +-----------------------------------+  |
+------------------------------------------------------------------------------+
```

- The overall rating shows "–", never 0, together with "No feedback yet" (FR4.4).
- The product table keeps its column headings, and a single row reads "No feedback yet."
- The feedback list says "No feedback yet." and links to the feedback page.

### M8. Analytics page, mixed states: loading, error, loaded (AC3.6.2 to AC3.6.4)
```
+------------------------------------------------------------------------------+
| Product Feedback                            Give feedback   [Analytics]      |
|                                                             ===========      |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Feedback analytics                                                           |
|                                                                              |
| +------------------------------------------------------------------------+   |
| | Overall rating      Loading...                                         |   |
| +------------------------------------------------------------------------+   |
|                                                                              |
| +----------------------------------+  +-----------------------------------+  |
| | Ratings by product               |  | Feedback                          |  |
| |                                  |  | Show: ( Recent ) [High] ( Low )   |  |
| | (!) Could not load the product   |  |                                   |  |
| | ratings.                         |  | Phone X                   5 / 5   |  |
| | [ Try again ]                    |  | 23 Dec 2026, 09:12                |  |
| |                                  |  | Best phone I have owned.          |  |
| |                                  |  | ...                               |  |
| +----------------------------------+  +-----------------------------------+  |
|                                                                              |
| Each section loads, fails and retries on its own. A request that has no      |
| answer after 10 seconds becomes that section's error.                        |
+------------------------------------------------------------------------------+
```

- **Three states per section:** each of the three sections has its own loading, error and loaded state (AC3.6.3).
- **Loading:** a section shows "Loading…" in its own area. While loading, the section keeps the height it had before, at least 120 pixels, so the page does not jump.
- **Error:** a section shows its own message and a "Try again" button that repeats only that section's request. The messages are:
  - "Could not load the overall rating."
  - "Could not load the product ratings."
  - "Could not load the feedback list."
- **Changing the filter:** only the list shows "Loading…". The filter buttons stay usable, and the result of the last button chosen wins (AC3.5.3).

## Page not found

### M9. Unknown address
```
+------------------------------------------------------------------------------+
| Product Feedback                            Give feedback    Analytics       |
| ---------------------------------------------------------------------------- |
|                                                                              |
| Page not found                                                               |
|                                                                              |
| There is no page at this address.                                            |
| Go to [Give feedback] or [Analytics].                                        |
+------------------------------------------------------------------------------+
```

## Stories covered

| Story | Mockups |
|-------|---------|
| US3.1 Submit feedback from the form | M1, M3, M4 |
| US3.2 Get validation messages before sending | M2 |
| US3.3 Keep my input when submission fails | M2 (API field messages), M5 |
| US3.4 See product ratings and the overall rating | M6, M7 |
| US3.5 Read 10 feedbacks and switch the filter | M6, M8 |
| US3.6 Understand loading, empty and error states | M7, M8 |
| US3.7 Move between the form and the dashboard | header on every mockup |
| (none) Unknown address | M9, a designer addition the person approved (RM8a). No story criterion was added for it. |
| US4.1 End-to-end check | M1 and M4 (submit), then M6 (see it under Recent) |

Groups 1 and 2 (US1.x, US2.x) are API stories with no screens of their own.
