# Proposal: two clarifications to the shared contract (from U2, u2-submission-api)

**To:** the lead, owner of `inception/contract-design/contract-summary.md`
**From:** Dev One, building U2
**Date:** 2026-12-24
**Status:** proposed. U2 is being built on these two points now. Please approve them, or tell me what to change.

Neither point changes what U1 shows or what U3 does. Each makes the contract's wording match a decision taken in U2's Functional Design review.

## 1. C5 status codes: 503 for any failure to open a database connection

**Contract today (C5 table):**
- 503: "MySQL cannot be reached within the 5-second connect timeout, or the connection is lost during the request".
- 500: "any other unexpected error, including a missing table".

On that wording, wrong credentials, an unknown database or "too many connections" would answer 500.

**Proposed wording:**
- **503:** a database connection cannot be opened for any reason. That covers refused, host unreachable, no answer within 5 seconds, wrong user or password, unknown database, and too many connections. It also covers a connection lost during the request, the U2 insert running past its 3-second limit, and a lock-wait timeout (MySQL error 1205; U2 sets the session's lock waits to 2 seconds so a blocked insert is abandoned rather than saved after the person was told it failed). The `message` texts are unchanged.
- **500:** every other error once a connection is open (for example a missing or mismatched table or a deadlock), and any other unexpected error. The `message` texts are unchanged.

**Effect on other units:**
- **U1:** none. ApiClient maps every 5xx to "could not submit" (U2), or "could not load" (U3) for each section.
- **U3:** for consistency, U3 should use the same split. Its messages are unchanged.

**Why:** a wrong password or a missing database is an availability problem for the person using the form, just like a stopped server. One rule ("could not connect" gives 503) is also easier to test the same way in both apps.

## 2. C4 shared examples: a README.md in shared/examples/

**Contract today (C4):** the files are listed as `[email-in-text.json, length.json, trimming.json, email-format.json]`. The schema line reads "each file under shared/examples/".

**Proposed wording:**
- Add `shared/examples/README.md` as documentation, not example data.
- For each of the four files, the README gives the fields an example applies to, the rule it checks, and the exact message for a rejected example. An email-in-text example with no `field` applies to both product and comment.
- `accept` means the whole field passes every rule.
- Both test suites (U2 pytest and U1 Vitest) must follow this table, and must load the four `.json` files by name, never by listing the folder.

**Effect on other units:**
- **U1:** its FeedbackRules tests must follow the README table and load the files by name.
- **U3:** none.

**Why:** without the table, U2's and U1's harnesses could check the same file against different rules. For example, a 101-character text with no `field` is a product-length reject but a comment-length pass.

**Related, already within the contract's rules:**
- The README also states that "letters" in both email rules means exactly A to Z and a to z, with no Unicode case folding.
- It states that an email inside text is rejected whatever comes before or after it.
- New shared examples pin both points.
