"""Tests of the secrets check in scripts/verify.sh (step 1/4), in a throwaway git repository.

Each test builds a sandbox repository under ``submission-api/.pytest_cache/verify-sandbox/``
(git-ignored), copies ``scripts/verify.sh`` into it, writes a sandbox ``submission-api/.env``
holding a FAKE password, runs the script with Git Bash and removes the sandbox afterwards.
The real ``.env`` and the real repository are never read or changed.

The sandbox also holds one badly formatted Python file, so when the secrets check passes the
script stops at step 2/4 (black) and never runs pytest inside the sandbox.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify.sh"
SANDBOX = Path(__file__).resolve().parents[1] / ".pytest_cache" / "verify-sandbox"

FAKE_PASSWORD = "fake-sandbox-pw 7319 #not-real"
SECRETS_PASSED = "No tracked .env file, and the password appears in no tracked or addable file."
SECRETS_FAILED = "verify.sh FAILED:"


def _git_bash() -> str | None:
    """Git Bash on Windows (never the WSL bash in System32); plain bash elsewhere."""
    if os.name != "nt":
        return shutil.which("bash")
    candidates: list[Path] = []
    git = shutil.which("git")
    if git:
        for parent in Path(git).resolve().parents:
            candidates.append(parent / "bin" / "bash.exe")
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432")):
        if base:
            candidates.append(Path(base) / "Git" / "bin" / "bash.exe")
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


BASH = _git_bash()
GIT = shutil.which("git")

pytestmark = [
    pytest.mark.skipif(BASH is None, reason="Git Bash (bash) was not found on this machine."),
    pytest.mark.skipif(GIT is None, reason="git was not found on this machine."),
]


def _clean_env() -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "VERIFY_PYTHON")
    }
    env["VERIFY_PYTHON"] = Path(sys.executable).as_posix()
    return env


def _git(*args: str) -> None:
    subprocess.run(
        [GIT or "git", "-c", "init.defaultBranch=main", *args],
        cwd=SANDBOX,
        env=_clean_env(),
        check=True,
        capture_output=True,
    )


def _make_writable_and_retry(function, path, _error) -> None:
    os.chmod(path, stat.S_IWRITE)
    function(path)


def _remove_sandbox() -> None:
    if SANDBOX.exists():
        shutil.rmtree(SANDBOX, onexc=_make_writable_and_retry)


@pytest.fixture
def sandbox() -> Iterator[Path]:
    """A fresh git repository with verify.sh, an ignored sandbox .env and a fake password."""
    _remove_sandbox()
    (SANDBOX / "scripts").mkdir(parents=True)
    (SANDBOX / "submission-api").mkdir()
    shutil.copyfile(VERIFY_SCRIPT, SANDBOX / "scripts" / "verify.sh")
    (SANDBOX / ".gitignore").write_text(".env\n", encoding="utf-8")
    (SANDBOX / "submission-api" / ".env").write_text(
        f"MYSQL_PASSWORD='{FAKE_PASSWORD}'\n", encoding="utf-8"
    )
    # Badly formatted on purpose: black --check fails, so the script stops at step 2/4.
    (SANDBOX / "submission-api" / "unformatted.py").write_text("x=1\n", encoding="utf-8")
    _git("init", "-q")
    _git("add", ".gitignore", "scripts/verify.sh", "submission-api/unformatted.py")
    try:
        yield SANDBOX
    finally:
        _remove_sandbox()


def _run_verify(folder: Path) -> tuple[int, str]:
    result = subprocess.run(
        [BASH or "bash", "scripts/verify.sh"],
        cwd=folder,
        env=_clean_env(),
        capture_output=True,
        timeout=180,
    )
    output = (result.stdout + result.stderr).decode("utf-8", errors="replace")
    return result.returncode, output


def test_a_tracked_env_file_fails_the_secrets_check(sandbox: Path) -> None:
    _git("add", "-f", "submission-api/.env")
    status, output = _run_verify(sandbox)
    assert status != 0
    assert f"{SECRETS_FAILED} a .env file is tracked by git: submission-api/.env" in output
    assert SECRETS_PASSED not in output
    assert "== 2/4" not in output
    assert FAKE_PASSWORD not in output
    assert "fake-sandbox-pw" not in output


@pytest.mark.parametrize("tracked", [True, False], ids=["tracked-file", "would-be-added-file"])
def test_the_password_in_a_file_fails_the_secrets_check(sandbox: Path, tracked: bool) -> None:
    (sandbox / "notes.txt").write_text(f"login: {FAKE_PASSWORD}\n", encoding="utf-8")
    if tracked:
        _git("add", "notes.txt")
    status, output = _run_verify(sandbox)
    assert status != 0
    assert f"{SECRETS_FAILED} the MYSQL_PASSWORD value appears in: notes.txt" in output
    assert SECRETS_PASSED not in output
    assert "== 2/4" not in output
    assert FAKE_PASSWORD not in output
    assert "fake-sandbox-pw" not in output


def test_without_either_problem_the_secrets_check_passes(sandbox: Path) -> None:
    status, output = _run_verify(sandbox)
    assert "== 1/4 Secrets check" in output
    assert SECRETS_PASSED in output
    assert SECRETS_FAILED not in output
    # The sandbox's unformatted file stops the script at black; pytest never runs there.
    assert "== 2/4" in output
    assert "== 4/4" not in output
    assert status != 0
    assert FAKE_PASSWORD not in output
    assert "fake-sandbox-pw" not in output


def test_an_empty_password_skips_the_search(sandbox: Path) -> None:
    (sandbox / "submission-api" / ".env").write_text("MYSQL_PASSWORD=\n", encoding="utf-8")
    (sandbox / "notes.txt").write_text(f"login: {FAKE_PASSWORD}\n", encoding="utf-8")
    status, output = _run_verify(sandbox)
    assert "MYSQL_PASSWORD is empty in submission-api/.env; the password search is skipped." in (
        output
    )
    assert SECRETS_PASSED in output
    assert status != 0  # stopped at black in the sandbox
