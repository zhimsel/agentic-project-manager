#!/usr/bin/env python3
"""Read and check CHANGELOG.md for the release workflows and the tests.

One implementation serves both, so a check that passes in a PR also passes in the release job.
Standard library only, like the rest of the repo.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEMVER = r"\d+\.\d+\.\d+"
VERSION_HEADER = re.compile(r"^## \[(" + SEMVER + r")\]$")


def parse_version(version):
    return tuple(int(part) for part in version.split("."))


def versions(text):
    """Versions of the `## [x.y.z]` headers, newest entry first."""
    return [m.group(1) for line in text.splitlines() if (m := VERSION_HEADER.match(line))]


def notes(text, version):
    """The body of one entry (without its header), or None if there is no such entry."""
    lines = text.splitlines()
    try:
        start = lines.index(f"## [{version}]") + 1
    except ValueError:
        return None
    body = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body).strip() + "\n"


def check_changelog(text, repo_url):
    """Problems with the entry headers and link definitions that GitHub Releases depends on."""
    errors = []
    seen = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("## "):
            continue
        match = VERSION_HEADER.match(line)
        if not match:
            errors.append(f"CHANGELOG.md:{number}: header must be `## [x.y.z]`, got `{line}`")
            continue
        version = match.group(1)
        if version in seen:
            errors.append(f"CHANGELOG.md:{number}: version {version} appears twice")
        seen.append(version)
        expected = f"{repo_url}/releases/tag/v{version}"
        definitions = re.findall(rf"^\[{re.escape(version)}\]: (\S+)$", text, re.MULTILINE)
        if not definitions:
            errors.append(f"CHANGELOG.md:{number}: missing `[{version}]: {expected}`")
        elif any(url != expected for url in definitions):
            errors.append(f"CHANGELOG.md:{number}: `[{version}]` must link to {expected}")
    for number, line in enumerate(text.splitlines(), 1):
        match = re.match(r"^\[#(\d+)\]: (\S+)$", line)
        if match and match.group(2) != f"{repo_url}/pull/{match.group(1)}":
            errors.append(f"CHANGELOG.md:{number}: `[#{match.group(1)}]` must link to {repo_url}/pull/{match.group(1)}")
    # Tracking tags (`latest`, `vX`, `vX.Y`) only ever move forward: backports are tagged by hand.
    order = [parse_version(v) for v in seen]
    if order != sorted(order, reverse=True):
        errors.append("CHANGELOG.md: entries must be newest first, in ascending semver order")
    return errors


def check_manifests(text, root):
    """The newest released version must be the plugin's, or users never see the update."""
    released = versions(text)
    if not released:
        return []
    errors = []
    plugin = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    if plugin.get("version") != released[0]:
        errors.append(
            f".claude-plugin/plugin.json: version is {plugin.get('version')!r}, "
            f"but the newest CHANGELOG.md entry is {released[0]}"
        )
    marketplace = json.loads((root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    # plugin.json wins silently over a marketplace entry's version, so a second copy only invites drift.
    for entry in marketplace.get("plugins", []):
        if "version" in entry:
            errors.append(f".claude-plugin/marketplace.json: plugin {entry.get('name')!r} must not set `version`")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("version", help="print the newest released version")
    notes_parser = sub.add_parser("notes", help="print one entry's release notes")
    notes_parser.add_argument("version")
    check_parser = sub.add_parser("check", help="validate CHANGELOG.md and the manifests")
    check_parser.add_argument("--repo-url", required=True, help="e.g. https://github.com/OWNER/REPO")
    args = parser.parse_args(argv)

    text = (args.root / "CHANGELOG.md").read_text(encoding="utf-8")
    if args.command == "version":
        released = versions(text)
        if not released:
            print("CHANGELOG.md has no released version", file=sys.stderr)
            return 1
        print(released[0])
    elif args.command == "notes":
        body = notes(text, args.version)
        if body is None:
            print(f"CHANGELOG.md has no entry for {args.version}", file=sys.stderr)
            return 1
        print(body, end="")
    else:
        errors = check_changelog(text, args.repo_url.rstrip("/")) + check_manifests(text, args.root)
        for error in errors:
            print(error, file=sys.stderr)
        return 1 if errors else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
