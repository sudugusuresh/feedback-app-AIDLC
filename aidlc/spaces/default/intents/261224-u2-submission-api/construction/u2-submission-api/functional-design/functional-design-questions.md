# Functional Design Questions: u2-submission-api (Feedback Submission API)

The requirements, stories, component catalogue and contracts the lead approved already settle almost everything this unit does: the endpoint, every rejection rule and its message, the rule order, the status codes, the table, the shared example files and the test database guard. These questions cover only the few corners those documents leave open. Each one changes what the API accepts or how it groups products, so it is yours to decide rather than mine.

## Q1. [Product owner] What counts as a "letter" in the two email rules

The email-in-text rule (FR6.4: no email address inside the comment or product) and the email format check (FR6.3) both talk about "letters", but no document says whether that means only the English alphabet or any alphabet. It matters for text like `josé@exemplo.com` or `ravi@exämple.com`. Whatever you pick applies to both rules, in the API and in the form (U1 uses the same shared example files).

A. English letters only (a to z, either case). `josé@exemplo.com` inside a comment is not caught, and the same text typed in the email field is refused as an invalid format.
B. Any letter in any alphabet. `josé@exemplo.com` inside a comment or product is refused with "Please remove the email address from this field.", and it is accepted in the email field. A shared example is added for it. (Recommended: the dashboard is public, so catching more real addresses protects the people who give feedback.)
X. Other (please specify)

[Answer]: A

## Q2. [Product owner] The exact shape of a valid email address

FR6.3 says only "local part, then @, then a domain with a dot", and the shared examples reject "bob@", "bob.example.com", "a b@c.com" and "ravi@example". Some values are still undecided, for example `a@b@c.com`, `o'brien@example.com` and `ravi@example.c0m`.

A. Use the same address shape as the email-in-text rule (FR6.4), applied to the whole value: one or more letters, digits or `.` `_` `%` `+` `-`, then exactly one `@`, then a domain of letters, digits, hyphens and dots with at least one dot, ending in 2 or more letters. `a@b@c.com`, `o'brien@example.com` and `ravi@example.c0m` are refused. (Recommended: one shape for both rules, easy to test from the shared files, and it matches every existing example.)
B. The same as A, but the part before `@` also allows the other characters email standards permit, such as `'` `!` `#` `&` `*` `/` `=` `?` `^` `{` `}` `~`. `o'brien@example.com` is accepted; `a@b@c.com` and `ravi@example.c0m` are still refused.
C. A looser check: exactly one `@`, no spaces, at least one character before `@`, and a dot in the domain with characters on both sides. `o'brien@example.com` and `ravi@example.c0m` are accepted; `a@b@c.com` is refused.
X. Other (please specify)

[Answer]: A

## Q3. [Developer] How product names that look the same are grouped

The product key (FR6.1) is built by trimming, collapsing inner spaces and lowercasing. The same visible word can still arrive as different characters: "café" typed with a single "é" character, or with "e" plus a separate accent mark, which some keyboards and copy-paste produce. The two look identical on the dashboard but would form two groups. The stored product name stays exactly as the person typed it (AC1.1.5) whatever you pick; only the key changes.

A. Normalize the characters to their standard composed form (Unicode NFC) before collapsing spaces and lowercasing. Both spellings of "café" form one group, while "café" and "cafe" stay different, as Domain Design set. (Recommended: fixes the invisible difference without merging words that really differ, and the key always fits its 300-character column.)
B. Keep FR6.1 exactly as written, with no normalization. The two spellings of "café" form two separate groups on the dashboard.
C. Normalize more aggressively (Unicode NFKC plus full case folding). Also merges full-width letters with normal ones and "Straße" with "STRASSE". A few rare characters expand so much that a 100-character name could exceed the 300-character key column, so those names would need an extra rule.
X. Other (please specify)

[Answer]: B

## Q4. [Developer] Requests that are not sent as JSON

The contract (C1) says the body is JSON, but not what happens when a request says it is something else, such as `Content-Type: text/plain` carrying valid JSON. A web page on any other site can send a `text/plain` POST from a visitor's browser without the browser's cross-origin check, so the answer decides whether other sites can save feedback through the API.

A. Accept only `Content-Type: application/json` (with or without a charset). Anything else is refused with 422 and the existing message "The request body must be a JSON object.", and nothing is saved. (Recommended: blocks posts from other sites and needs no new status code or message, so the contract stays as it is.)
B. Read the body as JSON whatever the Content-Type says. Other sites can then save feedback through a visitor's browser.
X. Other (please specify)

[Answer]: A

## Settled without a question

These corners have a sensible answer inside the approved documents, so I will design them this way unless you say otherwise:

- **Inner whitespace in the product key** is collapsed using the same set of characters as trimming (Unicode White_Space plus U+FEFF, contract "Whitespace" rule).
- **Line breaks and other characters** in the comment and product are stored exactly as sent. No new rule or message is added; the UI shows them as text (NFR3).
- **The email** is stored after trimming, with its case unchanged. It is never shown or returned, and it has no uniqueness rule (requirements A5).
- **A JSON body with the same field twice** uses the last value, which is how standard JSON parsers behave.
- **Request size**: no limit beyond the field limits. The app runs only on the local machine, and adding a 413 answer would change the contract.
- **Server logs** record the error type and the request path only, never the email, the comment or the product (the contract's "No internal details" rule keeps the cause out of answers; this keeps personal data out of logs).
- **An existing table with different columns** is left untouched by the create-schema command (it only creates the table when missing, ADR-006). A mismatch shows up as a 500 answer, and the README says to drop and recreate the development table.
