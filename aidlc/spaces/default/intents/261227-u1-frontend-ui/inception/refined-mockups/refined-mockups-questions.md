# Refined Mockups Questions

## Context

- **Screens:** two pages, the feedback form (FR1, US3.1 to US3.3) and the analytics dashboard (FR4, US3.4 to US3.6), linked to each other with no login (FR5, US3.7).
- **Already settled upstream, not asked again:** the four mandatory fields, the messages and their wording, the 10-second timeout with retry (D4), the loading, empty and error states (FR4.4), one-decimal averages (D1), local-time dates (NFR8), and the accessibility basics in NFR7 (visible labels, messages linked to fields, keyboard rating, nothing shown by colour alone).
- **No rough mockups:** the classic plan has no Ideation phase, so these mockups are designed directly from the stories and requirements.

Fill in each `[Answer]:` with a letter, or with your own words for X.

## Q1. [Designer] How should the rating be chosen on the form?
The requirements say only that the rating offers the whole numbers 1 to 5 and can be chosen with the keyboard (FR1.1, NFR7).

A. Five radio buttons in a row, labelled 1 to 5 with "Poor" under 1 and "Excellent" under 5. Arrow keys move between them (recommended)
B. Five stars that fill as you choose, built on hidden radio buttons so the keyboard and screen readers still work
C. A dropdown list with the values 1 to 5
X. Other (please specify)

[Answer]: A

## Q2. [Designer] When should the form check the fields?
Messages appear beside each field (FR1.2). The timing decides whether people see errors while they are still typing.

A. Check all fields when Submit is pressed. After that first attempt, re-check each field as it changes, so a message disappears once it is fixed. The comment shows a live "120 / 1000" character count (recommended)
B. Check each field when the person leaves it, and again on Submit, with the same character count
C. Check only when Submit is pressed, with no character count
X. Other (please specify)

[Answer]: A

## Q3. [Designer] How should "Feedback submitted" be shown?
The form is cleared after a successful submission, ready for the next entry (FR1.3).

A. A green status banner with a check icon above the form, reading "Feedback submitted". It stays until the person starts typing again or submits again, and screen readers announce it (recommended)
B. The same banner, but it disappears by itself after 5 seconds
X. Other (please specify)

[Answer]: A

## Q4. [Designer] How should the dashboard be laid out?
The dashboard has three sections: the overall rating, the product table and the list of 10 feedbacks with the Recent, High and Low filter (FR4.1 to FR4.3). Each section loads and fails on its own (AC3.6.3).

A. One column, top to bottom: an overall rating card (average and total count), the product table, then the feedback list. The filter is three toggle buttons, Recent, High and Low, above the list (recommended)
B. Overall rating card on top, then two columns on wide screens: the product table on the left and the feedback list on the right. Same filter buttons
C. One column as in A, but the filter is a dropdown list
X. Other (please specify)

[Answer]: B

## Q5. [Designer] How should each feedback in the list be shown?
A comment can be up to 1000 characters (FR6.2). The list shows product, rating, comment and date (FR4.3).

A. A card per feedback: product and rating ("4 / 5") on the first line, the date under them (for example "24 Dec 2026, 14:05" in the browser's local time), then the full comment, wrapped (recommended)
B. The same card, but comments longer than 200 characters are cut, with a "Show more" button to expand them
C. A table row per feedback, with the comment cut to one line
X. Other (please specify)

[Answer]: B

## Q6. [Designer] Which screen sizes must the pages support?
This sets the layout breakpoints and the accessibility check list.

A. Phones from 320 pixels wide up to desktops, laid out mobile-first, meeting WCAG 2.1 level AA (recommended)
B. Desktop and laptop screens only (1024 pixels and wider), meeting WCAG 2.1 level AA
X. Other (please specify)

[Answer]: B

## Q7. [Developer] How should the pages be styled?
There is no existing design system. The team's affirmed front-end tools are React (JavaScript), Vitest, React Testing Library, Prettier and ESLint.

A. Plain CSS with a small set of shared values (colours, spacing, font sizes) defined once as CSS variables. No UI library is added (recommended)
B. A component library such as Material UI
C. A utility CSS framework such as Tailwind CSS
X. Other (please specify)

[Answer]: A

## Q8. [Developer] What addresses should the two pages have?
Each page must open directly by its address, and each links to the other (FR5.1, AC3.7.1).

A. The feedback form at `/` and the dashboard at `/analytics`, using React Router. A header on both pages shows the app name and the links "Give feedback" and "Analytics", with the current page marked (recommended)
B. The form at `/feedback` and the dashboard at `/analytics`, with `/` sending people to `/feedback`. Same header
X. Other (please specify)

[Answer]: B
