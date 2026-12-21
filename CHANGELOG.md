# Release notes

All notable changes to this plugin are recorded in this file as new versions are released.

This plugin is versioned according to [Semantic Versioning](https://semver.org).
This changelog follows the [Common Changelog](https://common-changelog.org) format, with a few minor tweaks.

<!-- PLEASE READ "Releases" in CONTRIBUTING.md PRIOR TO EDITING THIS FILE -->
<!-- markdownlint-disable MD001 -- notes written in PRs sit below the Unreleased link, with no version header yet -->
<!-- markdownlint-disable MD053 -- duplicate link refs are intentional per-section (for GitHub Releases) -->

[Unreleased]: https://github.com/zhimsel/agentic-project-manager/compare/latest...HEAD
[_UNRELEASED CHANGES_][Unreleased]

> [!WARNING]
> Every project must run `/pm:upgrade` once after updating to this release.
>
> <details>
>
> Until it does, sessions make no project meta changes and `pm check` fails with `pluginVersion`, so checkpoints can't pass
> Projects without `plugin.version` in `pm.conf` count as 0.1, and below 1.0 every minor release counts as major.
>
> This release changes nothing else a project holds, so the upgrade only records `plugin.version = 0.2` in `pm.conf`, in one commit.
>
> </details>

### Changed

- Record the plugin version each project was last brought up to in `pm.conf`
- **Breaking:** During startup/checks, compare installed plugin version with last recorded version (from `pm.conf`)
    - _Minor releases will suggest `/pm:upgrade` at the next break._
    - _Major releases will **require** `/pm:upgrade` before any further project meta changes_.

### Added

- Add `pm version`, which prints the recorded and installed versions and the gap
- Add `pm version --record` to record the currently-used version
- Add the `/pm:upgrade` skill to update the project meta against plugin changes

## [0.1.0]

Initial (beta) release.

[0.1.0]: https://github.com/zhimsel/agentic-project-manager/releases/tag/v0.1.0
