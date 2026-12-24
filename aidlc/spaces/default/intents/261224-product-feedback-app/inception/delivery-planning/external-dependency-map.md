# External Dependency Map: Product Feedback Application

A **Bolt** is one build pass over a piece of the work, ending in something that runs and is tested.

No outside team, external API, data window or approval lead time holds up this work. Only the person's own machine and MySQL server sit outside the build.

| Item | Owner | Needed by | Lead time | Blocks | If it slips |
|------|-------|-----------|-----------|--------|-------------|
| MySQL connection details: server address and admin account | The person, who gave them in chat. They are kept only in `.env` and not recorded here. | Start of Bolt 1 code generation | Already given | b1-submission-api, b2-analytics-api | Code is written with placeholders. Tests cannot run until `.env` is filled in. |
| MySQL password in each `.env` | The person adds it themselves | Before the first test run of Bolts 1 and 2 | Minutes | The test runs of b1 and b2 | Tests stop with a clear connection error. Nothing is guessed. |
| Running the README SQL script once (databases) | The person | Before the first test run of Bolt 1 | Minutes | b1, b2 test runs | Same as above |
| MySQL 8.0.16 or newer (for the CHECK) | The person's server | Bolt 1 | none | none | The API's own rating check still applies. The README notes this. |
| Python 3, Node.js and npm installed locally | The person | Bolts 1 to 3 | Minutes | The matching Bolt | The README lists the versions to install. |
