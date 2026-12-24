# Delivery Planning: Questions

A **Bolt** is one build pass over a piece of the work, ending in something that runs and is tested.

**Already settled, so not asked again:**
- **Order:** you set the build order, Unit 2, then Unit 3, then Unit 1, and it is the only order the dependencies allow. No scoring model is needed to rank the work.
- **No walking skeleton** (a thin first slice through every part). The team practices are skeleton-off, matching the `classic` scope.
- **One at a time:** Bolts run one after another, since each unit depends on the one before it.
- **No outside team:** nothing is held up by another team. The only outside needs are your own MySQL server and its connection details, which are asked for when first needed.
- **Who builds:** the AI developer agent builds every Bolt, and you review it.

The questions below cover what is still open: how big each Bolt is, what to tackle first inside the work, and how the MySQL setup reaches you.

## Question 1: Bolt size

How big should each Bolt be?

A) One Bolt per unit: three Bolts, each ending in a merged pull request with its tests passing
B) Split the UI into two Bolts, the feedback page and then the analytics page, for four Bolts in all. The two API units stay one Bolt each.
X. Other (please specify)

[Answer]: A

## Question 2: What worries you most?

Which risk should each Bolt tackle first, inside its own work?

A) The browser and the API disagreeing on a check, such as email in text, lengths in emoji, or trimming. The shared example files are built and proven first in Unit 2, and reused first in Unit 1.
B) The MySQL setup: users, read-only access, test databases and the same-database guard. This is proven first in Unit 2, before any endpoint.
C) The UI states and accessibility: the busy state, the banners and focus. These are built first in Unit 1.
X. Other (please specify)

[Answer]: B

## Question 3: MySQL setup

How should the databases and users be set up on your MySQL server?

A) The README gives a short SQL script you run once as an admin. It creates the development and two test databases, and the U2 user, the read-only U3 user and the two test users, with the grants in contract C3. You choose the names and passwords and put them only in your `.env` files. Before Unit 2's code is generated, I ask you for the connection details.
B) You create the databases and users yourself, in your own way, and tell me the details when Unit 2's code is generated. The README only lists the grants each user needs.
X. Other (please specify)

[Answer]: X. Other: use the README SQL script (option A). The person gave the MySQL server address and admin user in chat; they are kept only in the uncommitted .env files and are not recorded here. The person adds the password to .env themselves.

## Follow-up: how the admin account is used

Should the apps use the admin account the person named, or only the setup script?

A) The admin account runs the setup script only; the apps use their own users (the analytics user read-only)
B) Both APIs and the tests connect with the admin account; the analytics API is no longer read-only at the database
X. Other (please specify)

[Answer]: B
