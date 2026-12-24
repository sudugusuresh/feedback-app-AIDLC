#!/usr/bin/env bash
# Local pipeline for the Feedback Submission API (U2). There is no CI server, so this runs
# on the developer's machine before every pull request (cicd-pipeline.md).
#
# Run from anywhere, in Git Bash on Windows (or any bash):   bash scripts/verify.sh
#
# Steps, stopping at the first failure with a non-zero exit status:
#   1. Secrets check: no .env file is tracked by git, and the MYSQL_PASSWORD value from
#      submission-api/.env appears in no file git tracks or would add. The password is never
#      printed: it reaches the fixed-string search on standard input only.
#   2. black --check .
#   3. ruff check .
#   4. pytest --cov=app --cov-report=term  (against the _test database; no coverage floor)
#
# Needs: git, Python 3.12+, and submission-api/.venv created by the README install steps
# (or VERIFY_PYTHON naming a Python that has the same packages).

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_DIR="$ROOT/submission-api"

fail() {
    echo "verify.sh FAILED: $*" >&2
    exit 1
}

# VERIFY_PYTHON may name another Python with the same packages (the secrets-check tests run
# this script in a throwaway repository that has no .venv of its own).
if [ -n "${VERIFY_PYTHON:-}" ]; then
    [ -x "$VERIFY_PYTHON" ] || fail "VERIFY_PYTHON does not name a runnable Python."
    PYTHON="$VERIFY_PYTHON"
elif [ -x "$API_DIR/.venv/Scripts/python.exe" ]; then
    PYTHON="$API_DIR/.venv/Scripts/python.exe"
elif [ -x "$API_DIR/.venv/bin/python" ]; then
    PYTHON="$API_DIR/.venv/bin/python"
else
    fail "submission-api/.venv not found. Create it and install requirements.txt (see README.md)."
fi

cd "$ROOT"

echo "== 1/4 Secrets check"
tracked_env="$(git ls-files | grep -E '(^|/)\.env$' || true)"
if [ -n "$tracked_env" ]; then
    fail "a .env file is tracked by git: $tracked_env (remove it with: git rm --cached <file>)"
fi

# Read exactly as app/settings.py does: no ${...} expansion.
READ_PASSWORD="import sys; from dotenv import dotenv_values; v = dotenv_values(sys.argv[1], interpolate=False).get('MYSQL_PASSWORD') or ''"

if [ -f "$API_DIR/.env" ]; then
    # First only ask whether a password is set (exit 0) or empty (exit 3); nothing is printed.
    set +e
    "$PYTHON" -c "$READ_PASSWORD; sys.exit(0 if v else 3)" "$API_DIR/.env"
    read_status=$?
    set -e
    if [ "$read_status" -eq 0 ]; then
        # The password goes from python-dotenv straight into git grep's standard input.
        set +e
        files_with_password="$(
            "$PYTHON" -c "$READ_PASSWORD; sys.stdout.write(v)" "$API_DIR/.env" |
                git grep -l -F -f - --untracked
        )"
        grep_status=$?
        set -e
        if [ "$grep_status" -eq 0 ]; then
            fail "the MYSQL_PASSWORD value appears in: $(echo "$files_with_password" | tr '\n' ' ')"
        elif [ "$grep_status" -ne 1 ]; then
            fail "the password search could not run (status $grep_status)"
        fi
    elif [ "$read_status" -eq 3 ]; then
        echo "MYSQL_PASSWORD is empty in submission-api/.env; the password search is skipped."
    else
        fail "could not read submission-api/.env (status $read_status)"
    fi
fi
echo "No tracked .env file, and the password appears in no tracked or addable file."

cd "$API_DIR"

echo "== 2/4 Format (black --check)"
"$PYTHON" -m black --check .

echo "== 3/4 Lint (ruff check)"
"$PYTHON" -m ruff check .

echo "== 4/4 Tests with coverage (pytest)"
"$PYTHON" -m pytest --cov=app --cov-report=term

echo "verify.sh passed."
