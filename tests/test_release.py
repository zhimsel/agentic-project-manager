"""Tests for .github/scripts/changelog.py, and the repo's own release metadata."""

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
URL = "https://github.com/OWNER/REPO"

_spec = importlib.util.spec_from_file_location("changelog", REPO / ".github" / "scripts" / "changelog.py")
changelog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(changelog)

ENTRIES = f"""# Release notes

[Unreleased]: {URL}/compare/latest...HEAD
[_UNRELEASED CHANGES_][Unreleased]

## [1.1.0]

### Added

* Add a thing ([#2])

[#2]: {URL}/pull/2
[1.1.0]: {URL}/releases/tag/v1.1.0

## [1.0.0]

### Added

* First release

[1.0.0]: {URL}/releases/tag/v1.0.0
"""


class RepoTest(unittest.TestCase):
    # REQ-PLAT-010
    def test_changelog_points_to_its_rules(self):
        self.assertRegex((REPO / "CHANGELOG.md").read_text(encoding="utf-8"), r"<!--[^>]*\"Releases\" in CONTRIBUTING\.md")

    # REQ-PLAT-009 REQ-PLAT-010
    def test_repo_changelog_and_manifests_agree(self):
        """The newest released version is the plugin's version: the one users update on."""
        text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual([], changelog.check_changelog(text, "https://github.com/zhimsel/agentic-project-manager"))
        self.assertEqual([], changelog.check_manifests(text, REPO))


class ParseTest(unittest.TestCase):
    # REQ-PLAT-010
    def test_versions_newest_first(self):
        self.assertEqual(["1.1.0", "1.0.0"], changelog.versions(ENTRIES))

    # REQ-PLAT-010
    def test_notes_are_one_entry_with_its_link_definitions(self):
        body = changelog.notes(ENTRIES, "1.1.0")
        self.assertTrue(body.startswith("### Added"))
        self.assertIn(f"[1.1.0]: {URL}/releases/tag/v1.1.0", body)
        self.assertNotIn("First release", body)

    def test_notes_for_a_missing_version(self):
        self.assertIsNone(changelog.notes(ENTRIES, "9.9.9"))


class CheckChangelogTest(unittest.TestCase):
    def check(self, text):
        return changelog.check_changelog(text, URL)

    # REQ-PLAT-010
    def test_good(self):
        self.assertEqual([], self.check(ENTRIES))

    # REQ-PLAT-010
    def test_header_without_link_reference(self):
        errors = self.check(ENTRIES.replace("## [1.0.0]", "## 1.0.0"))
        self.assertTrue(any("header must be" in e for e in errors), errors)

    # REQ-PLAT-010
    def test_missing_release_link(self):
        errors = self.check(ENTRIES.replace(f"[1.0.0]: {URL}/releases/tag/v1.0.0\n", ""))
        self.assertTrue(any("missing `[1.0.0]" in e for e in errors), errors)

    # REQ-PLAT-010
    def test_wrong_release_link(self):
        errors = self.check(ENTRIES.replace("releases/tag/v1.0.0", "releases/tag/v1.0.1"))
        self.assertTrue(any("must link to" in e for e in errors), errors)

    # REQ-PLAT-010
    def test_wrong_pr_link(self):
        errors = self.check(ENTRIES.replace("/pull/2", "/pull/3"))
        self.assertTrue(any("[#2]" in e for e in errors), errors)

    # REQ-PLAT-010
    def test_duplicate_version(self):
        errors = self.check(ENTRIES.replace("## [1.0.0]", "## [1.1.0]"))
        self.assertTrue(any("appears twice" in e for e in errors), errors)

    # REQ-PLAT-010
    def test_version_must_increase(self):
        errors = self.check(ENTRIES.replace("## [1.1.0]", "## [0.9.0]").replace("[1.1.0]:", "[0.9.0]:"))
        self.assertTrue(any("newest first" in e for e in errors), errors)

    # REQ-PLAT-010
    def test_unreleased_alone_is_fine(self):
        self.assertEqual([], self.check("# Release notes\n\n[_UNRELEASED CHANGES_][Unreleased]\n"))


class CheckManifestsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(REPO / ".claude-plugin", self.root / ".claude-plugin")

    def edit(self, name, change):
        path = self.root / ".claude-plugin" / name
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    # REQ-PLAT-009
    def test_matching_version(self):
        self.edit("plugin.json", lambda d: d.update(version="1.1.0"))
        self.assertEqual([], changelog.check_manifests(ENTRIES, self.root))

    # REQ-PLAT-009
    def test_plugin_version_behind_the_changelog(self):
        self.edit("plugin.json", lambda d: d.update(version="1.0.0"))
        errors = changelog.check_manifests(ENTRIES, self.root)
        self.assertTrue(any("plugin.json" in e and "1.1.0" in e for e in errors), errors)

    # REQ-PLAT-009
    def test_marketplace_must_not_repeat_the_version(self):
        self.edit("plugin.json", lambda d: d.update(version="1.1.0"))
        self.edit("marketplace.json", lambda d: d["plugins"][0].update(version="1.1.0"))
        errors = changelog.check_manifests(ENTRIES, self.root)
        self.assertTrue(any("marketplace.json" in e for e in errors), errors)

    # REQ-PLAT-009
    def test_nothing_released_yet(self):
        self.assertEqual([], changelog.check_manifests("# Release notes\n", self.root))


if __name__ == "__main__":
    unittest.main()
