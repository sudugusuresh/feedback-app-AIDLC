# Shared validation examples

These files are owned by the submission API (U2). The submission API's pytest suite and the
frontend's FeedbackRules Vitest suite (U1) both read them, and **both test suites must check
them exactly as this table says**. Tests load the four `.json` files by name. This README is
documentation, not example data.

Each file is a JSON list. Every example has `input`, `expected` (`accept` or `reject`) and
`reason`, and may have `field` (`product`, `email` or `comment`).

## How each file is checked

| File | Fields an example applies to | Rule it checks | Exact message for a `reject` example |
|------|------------------------------|----------------|--------------------------------------|
| `email-in-text.json` | `product` and `comment` when `field` is absent (each is checked); otherwise the named field | No email address inside the text (FR6.4) | `Please remove the email address from this field.` |
| `length.json` | the named field (`field` is always given) | Length in Unicode code points after trimming: product 100, comment 1000, email 254 (FR6.2) | `Product must be 100 characters or fewer.` / `Comment must be 1000 characters or fewer.` / `Email must be 254 characters or fewer.` |
| `trimming.json` | `product` and `comment` when `field` is absent (each is checked); otherwise the named field | Trim the edges, then a blank value is refused (FR2.4) | `Product is required.` / `Comment is required.` / `Email is required.` |
| `email-format.json` | `email` | The email address shape (FR6.3) | `Enter an email address like name@example.com.` |

- **`accept`** means the whole field passes every one of its rules. Every accepted input is
  fully valid for each field it applies to: for example, an accepted email in `length.json`
  is also a correctly shaped address.
- **`reject`** means the field fails with exactly the message in the table. The input passes
  the field's earlier rules, so the rule under test is the first one it fails.

## The email rules

- "Letters" means exactly A to Z and a to z, with no Unicode case folding. Characters such
  as the long s (U+017F) and the Kelvin sign (U+212A) are never letters.
- **An email address inside text** (`email-in-text.json`) is any part of the text that has
  letters, digits or `.` `_` `%` `+` `-`, then `@`, then a domain of letters, digits, hyphens
  and dots with at least one dot, whose part after the last dot is 2 or more letters. Whatever
  comes before or after that part does not matter. So `mail ravi@example.com.` and
  `ravi@example.com,thanks` are rejected.
- **The email field** (`email-format.json`) must be exactly that shape from start to end,
  with one `@`.

## When these files change

There is no CI, so the rule is run by hand: a pull request that changes `shared/examples/`
runs the submission API tests and the frontend tests before it merges.
