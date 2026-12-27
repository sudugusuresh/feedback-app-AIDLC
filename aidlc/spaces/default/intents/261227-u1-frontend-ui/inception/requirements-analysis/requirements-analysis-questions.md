# Requirements Analysis Questions

Your request is already detailed. These questions confirm the four assumptions you asked me to check, then close a few gaps the request leaves open. Fill in each `[Answer]:` with a letter, or with your own words for X.

## Q1. [Product owner] Is the rating a whole number from 1 to 5?
You listed this as an assumption to confirm. It decides what the form offers and what the submission API rejects (for example 0, 6, 3.5 or "abc").

A. Yes: whole numbers 1, 2, 3, 4 or 5 only (recommended)
B. No: allow half steps (1, 1.5, 2 ... 5)
X. Other (please specify)

[Answer]: A

## Q2. [Product owner] Do the dashboard filters work like this: Recent = newest 10, High = top 10 by rating, Low = bottom 10 by rating, with ties shown newest first?
You listed this as an assumption to confirm. "Ties" means feedbacks with the same rating (for High and Low) or the same created time (for Recent).

A. Yes, exactly as written (recommended)
B. Yes, but a tie on Recent (same created time) is broken by the higher record ID
X. Other (please specify)

[Answer]: A

## Q3. [Product owner] Products are grouped ignoring upper/lower case and extra spaces. Which spelling should the dashboard show for a group?
You listed the grouping rule as an assumption to confirm; it is applied as: trim leading and trailing spaces, collapse repeated inner spaces to one, compare case-insensitively. So "iPhone 15", " iphone   15 " and "IPHONE 15" count as one product. The open part is which spelling the dashboard displays for that group.

A. Confirm the grouping; show the spelling of the most recent feedback in the group (recommended: reflects current naming)
B. Confirm the grouping; show the spelling of the first feedback ever submitted for the group
C. Confirm the grouping; show the name in a normalized form (spaces collapsed, Title Case)
X. Other (please specify)

[Answer]: A

## Q4. [Product owner] Emails are never shown on the public dashboard. What should each entry in the 10-feedback list show?
You listed "emails are not shown" as an assumption to confirm. The analytics API would then never return the email at all, not just hide it in the UI.

A. Confirm: no email anywhere on the dashboard or in the analytics API; each entry shows product, rating, comment and the date submitted (recommended)
B. Confirm, and show product, rating and comment only (no date)
X. Other (please specify)

[Answer]: A

## Q5. [Product owner] How many decimal places should average ratings show?
This applies to each product's average and to the overall rating across all products (the overall rating is the average of every individual rating, not an average of product averages).

A. One decimal place, e.g. 4.3 (recommended)
B. Two decimal places, e.g. 4.27
X. Other (please specify)

[Answer]: A

## Q6. [Product owner] In what order should the per-product ratings be listed?
The request does not say, and the dashboard needs a fixed order.

A. Most feedback first (highest count), ties by product name A to Z (recommended)
B. Highest average rating first, ties by product name A to Z
C. Product name A to Z
X. Other (please specify)

[Answer]: A

## Q7. [Product owner] What length limits should the text fields have?
Limits stop very long input from breaking the table or the page. Both the form and the submission API enforce them, and a value over the limit gets a clear message.

A. Product name up to 100 characters, comment up to 1000 characters, email up to 254 characters (recommended)
B. Product name up to 255 characters, comment up to 5000 characters, email up to 254 characters
X. Other (please specify)

[Answer]: A

## Q8. [Developer] How strictly should the email be checked?
No email is ever sent, so the check is only about catching typos.

A. Standard format check only (something@domain.tld); no check that the address really exists (recommended)
B. Format check plus a check that the domain can receive email (DNS lookup)
X. Other (please specify)

[Answer]: A
