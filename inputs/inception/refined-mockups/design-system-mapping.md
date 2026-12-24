# Design System Mapping: Product Feedback Application

**Inputs:** `team-practices.md` (React in JavaScript, Prettier, ESLint, Vitest and React Testing Library), `requirements.md` (NFR7, NFR10), and `refined-mockups-questions.md` Q7 = A.

## Approach

- **No existing design system:** no design system or component library exists for this project, and none is added (RM7).
- **Styling:** the UI uses native HTML elements styled with plain CSS.
- **Shared values:** colours, spacing, type sizes and borders are defined once as CSS variables in one tokens file. Every component reads them from there.
- **Dependencies:** this keeps the UI's dependencies to React itself and a router (RM8). The only added runtime library is React Router, for the `/feedback`, `/analytics` and not-found routes. The person approved React Router as the routing library (review R-10).
- **Consistency:** each component's states (`interaction-spec.md`) use the same few classes, for example `is-error`, `is-selected` and `is-busy`, so every page looks the same.

## Design tokens

Defined in one file, for example `src/styles/tokens.css`, under `:root`.

### Colour

| Token | Value | Used for | Contrast target |
|-------|-------|----------|-----------------|
| `--color-text` | #1F2328 | body text, headings | at least 4.5:1 on every background below |
| `--color-text-muted` | #57606A | captions, dates, counts, "Loading…" | at least 4.5:1 on `--color-bg` and `--color-surface` |
| `--color-bg` | #FFFFFF | page background | — |
| `--color-surface` | #F6F8FA | cards, the rating card, table header | — |
| `--color-border` | #8C959F | field borders, card borders, radio rings | at least 3:1 on `--color-bg` (non-text) |
| `--color-primary` | #0B5CAD | primary button fill, links, selected toggle | at least 4.5:1 with white text; at least 4.5:1 as link text on white |
| `--color-primary-hover` | #084A8C | hover on primary button and links | as above |
| `--color-focus` | #0B5CAD | focus ring, 2 pixels, 2-pixel offset | at least 3:1 against what is next to it |
| `--color-success` | #1A7F37 | success text, icon and border | at least 4.5:1 on `--color-success-bg` |
| `--color-success-bg` | #EAF6EE | success banner tint | — |
| `--color-error` | #B42318 | error text, icon, field border, over-limit count | at least 4.5:1 on `--color-bg` and `--color-error-bg` |
| `--color-error-bg` | #FEF3F2 | error banner and section error tint | — |
| `--color-disabled` | #6E7781 | disabled button fill | text on it at least 4.5:1 |
| `--color-readonly-bg` | #F6F8FA | read-only fields while a request runs | field text stays `--color-text`, at least 4.5:1 |

- **Values are a starting point:** the values come from widely used accessible palettes. Each pair is checked with a contrast checker during Code Generation. A value that fails its target is darkened until it passes, and the change is noted. The targets do not change.
- **Not by colour alone:** colour never carries meaning by itself. Every success and error state also has an icon and text, and the selected toggle button and the current page link are also bold or underlined (NFR7).

### Spacing

| Token | Value | Used for |
|-------|-------|----------|
| `--space-1` | 4px | icon-to-text gap |
| `--space-2` | 8px | label-to-field gap, message under a field |
| `--space-3` | 16px | between fields, inside cards |
| `--space-4` | 24px | between sections, card padding |
| `--space-5` | 32px | page padding, gap between the two dashboard columns |
| `--space-6` | 48px | space above the page heading |

### Typography

| Token | Value | Used for |
|-------|-------|----------|
| `--font-family` | system-ui, -apple-system, "Segoe UI", Roboto, sans-serif | all text |
| `--font-size-base` | 1rem (16px) | body, fields, buttons |
| `--font-size-small` | 0.875rem (14px) | dates, counts, captions |
| `--font-size-h2` | 1.25rem (20px) | section headings |
| `--font-size-h1` | 1.75rem (28px) | page headings |
| `--font-size-stat` | 2rem (32px) | the overall average |
| `--line-height` | 1.5 | body text |
| `--font-weight-bold` | 600 | headings, current link, selected toggle, product name on a card |

Sizes use `rem`, so browser zoom and text-size settings scale them.

### Shape and layout

| Token | Value | Used for |
|-------|-------|----------|
| `--radius` | 6px | fields, buttons, cards, banners |
| `--border-width` | 1px | borders; 2px for a field in error |
| `--focus-ring` | 2px solid var(--color-focus), offset 2px | every focusable element |
| `--content-max` | 1200px | page content width |
| `--form-max` | 640px | feedback form width |
| `--target-min` | 44px | smallest click area of buttons, radios and toggles |

### Breakpoint

| Name | Value | Behaviour |
|------|-------|-----------|
| two-column | min-width 1024px | Dashboard shows the product table and feedback list side by side |
| below | under 1024px | The two columns stack into one |

Screen-size rule (the same in every file of this stage): designed and tested for screens 1024 px and wider. Below 1024 px the columns stack into one to support zoom (WCAG 1.4.10). Phones are not tested.

## Component mapping

Each component in `interaction-spec.md` maps to native elements and shared CSS classes. No third-party UI components are used.

| Component | Native elements | Shared classes and tokens | Mockups |
|-----------|-----------------|---------------------------|---------|
| AppHeader | `<header>`, `<nav>`, React Router links | `--color-primary`, `--font-weight-bold`, `is-current` | all |
| SkipLink | `<a href="#main">` | visible on focus only | all |
| TextField | `<label>`, `<input>` | `field`, `is-error`, `--color-border`, `--color-error` | M1 to M5 |
| TextArea + CharacterCount | `<label>`, `<textarea>`, `<p>` for the count | `field`, `count`, `is-over` | M1 to M5 |
| RatingInput | `<fieldset>`, `<legend>`, `<input type="radio">`, `<label>` | `choice-group`, `is-selected`, `--target-min` | M1 to M5 |
| SubmitButton | `<button type="submit">` | `button-primary`, `is-busy` | M1, M3 |
| StatusBanner | `<div role="status">` or `<div role="alert">`, `<button>` | `banner`, `banner-success`, `banner-error` | M4, M5 |
| FieldMessage | `<p id>` linked by `aria-describedby` | `field-message`, icon and `--color-error` | M2 |
| OverallRatingCard | `<section>`, `<h2>` | `card`, `--font-size-stat` | M6 to M8 |
| ProductRatingsTable | `<section>`, `<table>`, `<caption>`, `<th scope="col">` | `table`, numbers right-aligned | M6 to M8 |
| FilterToggle | `<fieldset>`, `<legend>`, `<input type="radio">` styled as buttons | `toggle-group`, `is-selected` | M6 to M8 |
| FeedbackCard | `<li>`, `<article>`, `<time>`, `<button aria-expanded>` | `card`, `--font-size-small` for the date | M6, M8 |
| SectionState | `<p>` and `<button>` inside each section | `section-loading`, `section-error`, `section-empty` | M7, M8 |
| NotFoundPage | `<main>`, `<h1>`, links | — | M9 |

## Icons

There are two icons: a check for success and a warning sign for errors. They are inline SVG, so no icon library is needed. Each has `aria-hidden="true"`, because the text beside it carries the meaning.

## Files (suggested)

The folder layout is settled in Units Generation and Code Generation. These names are a suggestion:

- `src/styles/tokens.css`: the variables above.
- `src/styles/base.css`: element defaults, the focus ring, the skip link, and the `.visually-hidden` helper.
- One CSS file per component, next to it, for example `RatingInput.css`. These files use only the variables.

Prettier formats the CSS files, as for the rest of the frontend (NFR10).
