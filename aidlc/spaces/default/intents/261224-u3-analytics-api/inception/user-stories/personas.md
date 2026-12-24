# Personas

Two personas, as chosen in `user-stories-questions.md` Q1. Both personas use public pages and never log in (`requirements.md` FR5.1).

## P1 Feedback Giver (primary)

- **Role**: anyone who uses one of the products and opens the public feedback form.
- **Goals**:
  - say what they think of a product in under a minute;
  - know for certain that the feedback was received.
- **Pain points**:
  - forms that lose what they typed after an error;
  - vague error messages;
  - having to create an account just to leave feedback.
- **Context**: arrives with one product in mind. Types the product name in their own words and spelling. Gives an email because the form requires it, and expects that email never to appear publicly.
- **Tech comfort**: low to medium.
- **Frequency**: occasional, one or a few submissions.
- **Served by**: Unit 2 (Feedback Submission API) and the feedback page of Unit 1.

## P2 Insights Viewer (secondary)

- **Role**: anyone who opens the public analytics dashboard. This is typically a product owner checking how products are rated, but no login or role is required.
- **Goals**:
  - see at a glance which products get the most feedback and how they are rated;
  - see the overall rating;
  - read the latest, best and worst comments.
- **Pain points**:
  - the same product split across several spellings;
  - averages that are hard to trust because of rounding or ordering surprises;
  - blank or broken pages when there is no data yet.
- **Context**: opens the dashboard from time to time and switches between the Recent, High and Low lists.
- **Tech comfort**: medium.
- **Frequency**: regular, for example weekly.
- **Served by**: Unit 3 (Feedback Analytics API) and the analytics page of Unit 1.

## Relationship and priority

The Feedback Giver produces the data and the Insights Viewer consumes it. P1 ranks first because the dashboard has nothing to show without submissions. The two personas never interact directly. The Insights Viewer never sees the Feedback Giver's email (`requirements.md` FR3.4, FR4.5).
