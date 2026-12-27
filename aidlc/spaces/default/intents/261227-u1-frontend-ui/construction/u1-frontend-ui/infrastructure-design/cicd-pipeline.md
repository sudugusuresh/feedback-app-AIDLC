# Delivery Pipeline: u1-frontend-ui

There is no CI server. The developer runs these checks before the pull request is merged. **A check that fails, or was not done, blocks the merge.** The one exception is the recorded result in hand check 3.

**Inputs:** `performance-design.md`, `security-design.md`, `logical-components.md`, `functional-spec.md`, and the team practices.

Commands are for Git Bash.

## Checks in `frontend/`

| # | Check | Command | Passes when |
|---|-------|---------|-------------|
| 1 | Install | `npm ci` | it finishes from the lock file |
| 2 | Format | `npm run format:check` | Prettier reports nothing, here and on a fresh clone (see "Line endings") |
| 3 | Lint | `npm run lint` | no errors and no warnings |
| 4 | Tests with coverage | `npm run coverage` | all tests pass; coverage is reported, with no minimum |
| 5 | Tests without `.env` | see "Tests without .env" | all tests pass, and `.env` is back in place |
| 6 | Build with a bad setting | see "Build with a bad setting" | both builds fail, each naming its own setting |
| 7 | Build | `npm run build` | it finishes with the two settings in place |
| 8 | Audit of browser packages | `npm audit --omit=dev` | no known problem |
| 9 | Audit of all packages | `npm audit` | no known problem in Vite or a package Vite uses. Other development-only problems are listed in the pull request |

When check 8 or 9 finds a blocking problem that has no fixed version, the person decides.

### Tests without .env

The file is moved aside and always put back, even when a test fails or the run is stopped:

```bash
(
  cd frontend
  trap 'if [ -f .env.moved ]; then mv .env.moved .env; fi' EXIT
  if [ -f .env ]; then mv .env .env.moved; fi
  npm test
)
```

### Build with a bad setting

A value given on the command line wins over `.env`, so the file is not touched. The trailing slash makes the value invalid:

```bash
(cd frontend && VITE_SUBMISSION_API_URL=http://127.0.0.1:8000/ npm run build)
(cd frontend && VITE_ANALYTICS_API_URL=http://127.0.0.1:8001/ npm run build)
```

### Line endings

`frontend/.gitattributes` holds `* text=auto eol=lf`, so git checks the files out the way Prettier expects on every machine. The root `.gitattributes` is not changed. To confirm it, after the work is committed on its branch:

```bash
check="$(mktemp -d)/clone"
git clone --branch u1-frontend-ui . "$check"
(cd "$check/frontend" && npm ci && npm run format:check)
```

## Checks at the repository root

| # | Check | Passes when |
|---|-------|-------------|
| 10 | `git ls-files \| grep -E '(^\|/)\.env'` | it lists only `.env.example` files |
| 11 | `git check-ignore frontend/.env frontend/.env.local` | it prints both |
| 12 | The four searches below | as stated for each |
| 13 | Read the README's UI and end-to-end sections | no MySQL host, port, user, password or real database name; the `VITE_` warning is there |
| 14 | `git diff --stat main -- shared submission-api analytics-api` | empty |

### Searches

`git grep --untracked` also covers new files and skips ignored ones. The three folders are left out by name as well.

```bash
skip=(':(exclude)frontend/node_modules' ':(exclude)frontend/dist' ':(exclude)frontend/coverage')
terms='dangerouslySetInnerHTML|innerHTML|outerHTML|insertAdjacentHTML|document\.write|console\.|localStorage|sessionStorage|indexedDB|document\.cookie'

# A. Application code
git grep --untracked -nE "$terms" -- frontend/src "${skip[@]}"

# B. Tests
git grep --untracked -nE "$terms" -- frontend/tests "${skip[@]}"

# C. MySQL details, application code and tests
git grep --untracked -niE 'mysql|:3306' -- frontend "${skip[@]}"

# D. The real password and database names, read from the API settings and never printed
sed -nE "s/^MYSQL_(PASSWORD|DATABASE|TEST_DATABASE)=['\"]?([^'\"\r]+).*/\2/p" submission-api/.env analytics-api/.env |
  git grep --untracked -lF -f - -- frontend README.md "${skip[@]}"
```

| Search | Passes when |
|--------|-------------|
| A | nothing is found |
| B | every match is a test that proves the rule, for example that storage stays empty or that nothing is written to the console. Tests may read these names; they may not hold secrets, real emails or real database names |
| C | nothing is found, in code or tests |
| D | nothing is found. It needs both API `.env` files filled in, and it is run while they name the end-to-end database and again after they are restored. If a database name is an ordinary word, such as one the README uses anyway, each listed file is read to decide |

## Checks done by hand

These follow the root README. Each result goes in the pull request.

| # | Check | Expected result |
|---|-------|-----------------|
| 1 | End-to-end check with both real APIs (US4.1) | "Feedback submitted" appears. The first Recent entry is "Phone X", rating 4, "End-to-end check", with no email. The table shows "Phone X", count 1, average 4.0. The console shows no CORS error |
| 2 | Accessibility: keyboard only | Every control can be reached and used, focus is always visible, and nothing traps it |
| 3 | Start with port 3000 in use | Held on the address Vite really uses (`::1` on this machine): the start stops with an error. Held on `127.0.0.1`: the result is recorded and does not block, because it is a known limit (`security-design.md`) |
| 4 | Accessibility: screen reader | Labels, field messages, "Submitting…", banners and list changes are read out |
| 5 | Accessibility: 200% and 400% zoom | Text and controls stay usable, the columns stack, and nothing scrolls sideways |

## Merge

1. The work is on its own short-lived branch, `u1-frontend-ui`, cut from `main`.
2. A pull request on GitHub is squash-merged into `main` as one commit named `u1-frontend-ui`.

## Deployment, promotion and rollback

- **Deployment and promotion:** none. "Released" means merged into `main`, with tests passing and the README steps working.
- **Rollback:** revert the squash commit in a new pull request. The UI stores nothing, so no data needs undoing.

## Secrets

The pipeline uses none. The two UI settings are addresses, not secrets. The APIs' MySQL details stay in their own `.env` files, which the person fills in.
