# Team Allocation: Product Feedback Application

A **Bolt** is one build pass over a piece of the work, ending in something that runs and is tested. A **mob** is the group that builds a Bolt together.

**How the team was chosen:** the `classic` scope runs no Team Formation stage. Every Bolt is therefore built by the AI developer agent (`aidlc-developer-agent`), and the person reviews and approves each checkpoint. There is only one team, so no Program Board (a cross-team schedule) is needed.

| Bolt | Unit | Mob | Person's role |
|------|------|-----|---------------|
| b1-submission-api | U2 u2-submission-api | aidlc-developer-agent | Gives the MySQL connection details, adds the password to `.env`, runs the README SQL script, reviews and merges the pull request |
| b2-analytics-api | U3 u3-analytics-api | aidlc-developer-agent | Adds the same details to `analytics-api/.env`, reviews and merges |
| b3-frontend-ui | U1 u1-frontend-ui | aidlc-developer-agent | Reviews, runs the manual end-to-end check (US4.1), merges |

Who builds the units is recorded separately when Construction starts.
