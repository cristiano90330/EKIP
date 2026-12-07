"""Check the root README pair between the selected Git trees."""

import argparse
import re
import subprocess


READMES = ("README.md", "README.zh-CN.md")
LANGUAGE_SWITCH = re.compile(
    r"^\s*(?:\*\*)?\[English\]\((?:\./)?README\.md\)\s*\|\s*"
    r"\[简体中文\]\((?:\./)?README\.zh-CN\.md\)(?:\*\*)?\s*$", re.MULTILINE
)


def git(*args, **kwargs):
    return subprocess.run(["git", *args], check=True, capture_output=True, **kwargs).stdout


def check(base, head):
    if base and set(base) == {"0"}:
        base = git("hash-object", "-t", "tree", "--stdin", input=b"").decode().strip()
    changed = set(git("diff", "--name-only", "--no-renames", "-z", base, head,
                      "--", *READMES).split(b"\0"))
    errors = []
    for filename in READMES:
        try:
            content = git("show", f"{head}:{filename}").decode("utf-8")
        except subprocess.CalledProcessError:
            errors.append(f"{filename} is missing at the head commit.")
            continue
        if not LANGUAGE_SWITCH.search("\n".join(content.splitlines()[:12])):
            errors.append(f"{filename} needs both language links in the first 12 lines.")
    if sum(filename.encode() in changed for filename in READMES) == 1:
        errors.append("Update README.md and README.zh-CN.md together.")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()
    errors = check(args.base, args.head)
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
