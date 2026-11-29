#!/usr/bin/env python3
"""Print the README badge lines for this repo, for rjstone/plugin-ci's badges.yml.

One badge per line: name|label|message|color, with an optional |logo.

    python3 scripts/badge_spec.py --status success --log tests.log

--status is the test job's status (success, failure, cancelled).
--log is the captured output of the unittest runs; every "Ran N tests" summary in it is added
up, and skipped tests count as neither passed nor failed. Without a log, or with no summary in
it, there is no tests badge.

version: the newest vX.Y.Z git tag, or "unreleased" while there is none.
skills: the number of skills/<name>/SKILL.md files.
license: from the first line of LICENSE.
"""
import argparse
import pathlib
import re
import subprocess  # nosec B404 - runs git with a fixed argv

ROOT = pathlib.Path(__file__).resolve().parent.parent


def count_tests(text):
    """(passed, failed) summed over every unittest summary in text."""
    passed = failed = 0
    for match in re.finditer(r"^Ran (\d+) tests? in .*\n\n(OK|FAILED)(?: \(([^)]*)\))?", text, re.M):
        ran = int(match.group(1))
        parts = dict(
            (key, int(value))
            for key, value in re.findall(r"(\w[\w ]*?)=(\d+)", match.group(3) or "")
        )
        bad = parts.get("failures", 0) + parts.get("errors", 0)
        failed += bad
        passed += ran - bad - parts.get("skipped", 0) - parts.get("expected failures", 0)
    return passed, failed


def latest_tag(root=ROOT):
    try:
        out = subprocess.run(  # nosec B603 B607
            ["git", "tag", "--list", "v[0-9]*", "--sort=-v:refname"],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return ""
    for line in out.splitlines():
        if re.fullmatch(r"v\d+\.\d+\.\d+", line.strip()):
            return line.strip()
    return ""


def license_name(root=ROOT):
    try:
        first = (root / "LICENSE").read_text(encoding="utf-8").strip().splitlines()[0]
    except (OSError, IndexError):
        return ""
    name = re.sub(r"\s+License$", "", first.strip())
    return name if re.fullmatch(r"[0-9A-Za-z.+ ()-]+", name) else ""


def lines(status, log_text, root=ROOT):
    tag = latest_tag(root)
    out = [f"version|version|{tag}|blue" if tag else "version|version|unreleased|lightgrey"]
    out.append(f"skills|skills|{len(list((root / 'skills').glob('*/SKILL.md')))}|blue")
    if status == "success":
        out.append("check|check|passing|brightgreen|githubactions")
    elif status == "failure":
        out.append("check|check|failing|red|githubactions")
    else:
        out.append(f"check|check|{re.sub(r'[^a-z]', '', status) or 'unknown'}|lightgrey|githubactions")
    passed, failed = count_tests(log_text)
    if failed:
        out.append(f"tests|tests|{failed} failed|red")
    elif passed:
        out.append(f"tests|tests|{passed} passed|brightgreen")
    name = license_name(root)
    if name:
        out.append(f"license|license|{name}|blue")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--status", default="success")
    parser.add_argument("--log", default="")
    args = parser.parse_args()
    text = ""
    if args.log:
        try:
            text = pathlib.Path(args.log).read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
    print("\n".join(lines(args.status, text)))


if __name__ == "__main__":
    main()
