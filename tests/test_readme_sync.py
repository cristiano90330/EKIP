"""Exercise the README check against real commit ranges."""

from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_readme_sync.py"
EN, ZH = "README.md", "README.zh-CN.md"
LINKS = "[English](README.md) | [简体中文](README.zh-CN.md)\n"


@pytest.fixture
def repo(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "-q")
    git("config", "user.name", "README sync test")
    git("config", "user.email", "readme@example.test")

    def write(name, content):
        (tmp_path / name).write_text(content, encoding="utf-8")

    def commit():
        git("add", "--all")
        git("commit", "-qm", "fixture")
        return git("rev-parse", "HEAD")

    def check(base):
        return subprocess.run([sys.executable, str(SCRIPT), base, git("rev-parse", "HEAD")],
                              cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")

    return tmp_path, write, commit, check


@pytest.mark.parametrize("changes,expected", [((EN,), 1), ((ZH,), 1), ((EN, ZH), 0), ((), 0)])
def test_pair_across_multiple_commits(repo, changes, expected):
    _, write, commit, check = repo
    for name in (EN, ZH):
        write(name, LINKS)
    base = commit()
    for name in changes:
        write(name, LINKS + "Updated\n")
        commit()
    write("unrelated.txt", "Last commit only changes this file.")
    commit()
    result = check(base)
    assert result.returncode == expected, result.stdout + result.stderr


@pytest.mark.parametrize("operation", ["delete", "rename", "missing_in_both", "broken_link"])
def test_missing_or_broken_readme(repo, operation):
    directory, write, commit, check = repo
    write(EN, LINKS)
    if operation != "missing_in_both":
        write(ZH, LINKS)
    base = commit()
    if operation == "delete":
        (directory / ZH).unlink()
    elif operation == "rename":
        (directory / ZH).rename(directory / "README.zh.md")
    elif operation == "broken_link":
        write(ZH, LINKS.replace("README.md", "README.old.md"))
        write(EN, LINKS + "Update\n")
    write("unrelated.txt", "Ensure a commit.")
    commit()
    result = check(base)
    assert result.returncode == 1, result.stdout + result.stderr
    assert ("needs both language links" if operation == "broken_link" else "is missing") in result.stdout


def test_initial_push_and_readme_pair_addition(repo):
    _, write, commit, check = repo
    write("unrelated.txt", "Existing file.")
    base = commit()
    write(EN, LINKS)
    write(ZH, LINKS)
    commit()
    for before in (base, "0" * 40):
        result = check(before)
        assert result.returncode == 0, result.stdout + result.stderr
