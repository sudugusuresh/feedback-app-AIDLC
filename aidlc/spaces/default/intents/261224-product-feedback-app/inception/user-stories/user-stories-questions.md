# User Stories Plan and Questions

## Story plan

- **Personas:** drawn from the request. There are people who submit feedback, and people who read the dashboard (Q1).
- **Format:** "As a [persona], I want [goal], so that [benefit]". Each story meets the INVEST criteria and has 3–6 Given/When/Then acceptance criteria. IDs follow the form `US{group}.{seq}` / `AC{group}.{seq}.{n}`.
- **Priority:** MoSCoW for each story (Q3). The MVP boundary is decided later, in Delivery Planning.
- **Breakdown:** set by Q2.
- **Source:** `inception/requirements-analysis/requirements.md` (FR1–FR6, NFR1–NFR10).

Fill in each `[Answer]:` with a letter, or with your own words for X.

## Q1. [Product owner] Which personas should the stories be written for?
Every story names the person it serves.

A. Two personas: a Feedback Giver (anyone using the public form) and an Insights Viewer (anyone opening the dashboard, typically a product owner) (recommended)
B. Three personas: Feedback Giver, Product Owner (reads insights to decide what to improve) and Casual Visitor (browses the public dashboard)
X. Other (please specify)

[Answer]: A

## Q2. [Product owner] How should the stories be broken down?
Your build order puts both APIs before the UI, so each story needs criteria that can be checked before the UI exists.

A. By user feature (submit feedback, view product ratings, view the feedback list and so on). Each story has API-level criteria, checked in Units 2 and 3, and UI-level criteria, checked in Unit 1 (recommended)
B. By unit of work: separate stories for the submission API, the analytics API and the UI
X. Other (please specify)

[Answer]: B

## Q3. [Product owner] How should priorities be assigned?
Priorities guide what Delivery Planning puts first.

A. Everything you asked for is Must Have. Behaviour I added as assumptions (double-submit protection, timeouts, accessibility details) is Should Have (recommended)
B. Everything is Must Have, including the added behaviour
X. Other (please specify)

[Answer]: B

## Q4. [Product owner] How should averages be rounded to one decimal?
The product lead flagged this (finding R-01). Ratings of 3, 3, 3 and 4 average 3.25, which can show as 3.3 or 3.2 depending on the rule.

A. Round half up, so 3.25 shows 3.3; a whole number shows with its decimal, e.g. 4.0 (recommended)
B. Round half to even (banker's rounding), so 3.25 shows 3.2 and 3.35 shows 3.4; a whole number shows as 4.0
X. Other (please specify)

[Answer]: A

## Q5. [Product owner] What happens if someone types an email address inside a comment or product name?
The product lead flagged this (finding R-02). The rule "emails are not shown" covers the submitter's email field. A comment could still contain text like "write to me at bob@x.com", and the dashboard is public.

A. Show comments exactly as written; only the submitter's email field is hidden (recommended: simplest, and the writer chose to share it)
B. Mask email-like text in comments and product names on the dashboard (e.g. b***@x.com)
C. Reject a submission whose comment or product name contains an email address, with a clear message
X. Other (please specify)

[Answer]: C
