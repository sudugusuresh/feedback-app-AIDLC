# Accessibility Checklist: Product Feedback Application

**Target:** WCAG 2.1 level AA (RM6, Q6 = B).
**Screen-size rule:** designed and tested for screens 1024 px and wider. Below 1024 px the columns stack into one to support zoom. Phones are not tested.
**Inputs:** `requirements.md` NFR7 (visible labels, messages linked to fields, keyboard rating, nothing shown by colour alone), `stories.md` AC3.2.4, and `mockups.md` and `interaction-spec.md` from this stage.

## How each item is checked

- **Test:** an automated Vitest and React Testing Library test in Unit 1. It queries by role and label, so a missing label or role fails the test. These tools are already affirmed for the team, so no new tool is added.
- **Manual:** a short manual pass recorded in the README with the other run steps. It covers the keyboard only, Windows Narrator or NVDA, and 200% and 400% browser zoom.
- **Contrast:** each colour pair in `design-system-mapping.md` is checked with a contrast checker during Code Generation.

## Checklist

### Perceivable

| # | WCAG | Requirement | Where | Check |
|---|------|-------------|-------|-------|
| A1 | 1.1.1 | The two icons are decorative (`aria-hidden="true"`); the text beside them carries the meaning | StatusBanner, FieldMessage, section errors | Test |
| A2 | 1.3.1 | Every field has a `<label>`; the rating and the filter are `<fieldset>`s with a `<legend>`; the product table uses `<caption>` and `<th scope="col">`; the list is a `<ul>` | all inputs, table, list | Test |
| A3 | 1.3.1 | Headings run h1, then h2, with no skipped levels (see "Page titles and headings" in `interaction-spec.md`) | both pages | Test |
| A4 | 1.3.2 | The reading order matches the visual order. Below 1024 pixels, the rating card, the product table and the feedback list stack in that order | dashboard | Manual |
| A5 | 1.4.1 | Colour is never the only signal. Errors have an icon and text; the selected toggle button and the current page are bold or underlined; an over-limit count also says, for example, "1003 / 1000" | all states | Test (text present), Manual (look) |
| A6 | 1.4.3 | Text contrast is at least 4.5:1, including muted text, banner text on its tint, and button labels | tokens | Contrast |
| A7 | 1.4.4 | The page works at 200% text size. Sizes use `rem` | both pages | Manual |
| A8 | 1.4.10 | At 400% zoom (about 320 CSS pixels wide), the two columns stack into one and nothing scrolls sideways. Long product names and words wrap (`overflow-wrap: anywhere`), so the product table fits too | dashboard, form | Manual |
| A9 | 1.4.11 | Field borders, radio rings and the focus ring have at least 3:1 contrast | tokens | Contrast |
| A10 | 1.4.12 | Text spacing can be increased without clipping; boxes grow with their text | cards, banners | Manual |

### Operable

| # | WCAG | Requirement | Where | Check |
|---|------|-------------|-------|-------|
| B1 | 2.1.1 | Everything works with the keyboard: links, fields, the rating (arrow keys), Submit, "Try again", the filter (arrow keys) and "Show more" | both pages | Test (keyboard events), Manual |
| B2 | 2.1.2 | There is no keyboard trap. The page has no pop-ups or modals | both pages | Manual |
| B3 | 2.4.1 | "Skip to main content" is the first link and moves focus to `<main>` | AppHeader | Test |
| B4 | 2.4.2 | Each page has its own tab title, for example "Give feedback - Product Feedback" | routes | Test |
| B5 | 2.4.3 | Focus order follows the layout. Where focus goes after each event is set in the Focus table under "Banner rules" in `interaction-spec.md`:
- after a failed browser check, to the first field with a message;
- after "Try again", to the Submit button;
- after an API field rejection, to the first rejected field;
- after an error that names no field, to the error banner;
- after success, to the success banner. | feedback page | Test |
| B6 | 2.4.4 | Link and button text says where it goes or what it does ("Give feedback", "Analytics", "Try again", "Show more") | all | Manual |
| B7 | 2.4.7 | Every focusable element shows a 2-pixel focus ring; `outline: none` is never used without it | tokens, base.css | Manual |
| B8 | 2.2.1 | The page has no time limit. The 10-second request timeout ends a request, not the person's session, and their typed data is kept (D4) | feedback page | Test (AC3.3.5) |
| B9 | 2.5.5 (AAA, applied anyway) | Click areas are at least 44 × 44 pixels for radios, toggles and buttons | tokens | Manual |

### Understandable

| # | WCAG | Requirement | Where | Check |
|---|------|-------------|-------|-------|
| C1 | 3.1.1 | `<html lang="en">` | index.html | Test |
| C2 | 3.2.2 | Choosing a rating does nothing but select it; choosing a filter only reloads the list, which is the expected result of that control (FR4.3) | form, dashboard | Manual |
| C3 | 3.2.3 | The header is the same on every page | all | Manual |
| C4 | 3.3.1 | Each error is described in text under its field and is linked to that field through `aria-describedby`, so screen readers read it with the field's label. The test checks the link, not the wording, so the mandated "Please remove the email address from this field." passes as written (see "Field messages" in `interaction-spec.md`) | form | Test |
| C7 | 3.3.1 | While a request runs:
- the text fields are read-only;
- rating changes are ignored, and the chosen rating is kept;
- Submit has `aria-disabled`, and clicks and Enter are ignored;
- the form has `aria-busy`;
- a live status region announces "Submitting…" wherever focus is. | form | Test |
| C5 | 3.3.2 | Labels sit above the fields; "All fields are required." is stated before the form | form | Test |
| C6 | 3.3.3 | Each message says how to fix the problem, for example "Enter an email address like name@example.com." | form | Test |

### Robust

| # | WCAG | Requirement | Where | Check |
|---|------|-------------|-------|-------|
| D1 | 4.1.2 | Native elements are used for every control. `aria-invalid`, `aria-describedby`, `aria-expanded`, `aria-current`, `aria-disabled` (busy Submit and rating) and `aria-busy` (the form while submitting, and each dashboard section while loading) are set as listed in `interaction-spec.md` | all components | Test |
| D2 | 4.1.3 (2.1) | Status messages are announced without moving focus where focus is not moved: "Feedback submitted" (`role="status"`), errors (`role="alert"`), and the list reload, which announces the number actually shown ("Showing 4 feedbacks, High", "Showing 1 feedback, Recent", "No feedback yet"; `aria-live="polite"`) | banner, list | Test |

## NFR7 and AC3.2.4 covered

| NFR7 item | Checklist items |
|-----------|-----------------|
| Every form field has a visible label | A2, C5 |
| Each validation message is linked to its field for screen readers | C4, D1 |
| The rating can be chosen with the keyboard | B1 |
| Error and success messages are not shown by colour alone | A1, A5 |

## Not in scope

- **Phones:** they are not tested (RM6). The stacking rule in A8 exists for zoom.
- **Formal audit:** no formal audit or certification is planned. The checks above are the standard for this local tool.
