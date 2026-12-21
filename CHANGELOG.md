# Release notes

All notable changes to this plugin are recorded in this file as new versions are released.

This plugin is versioned according to [Semantic Versioning](https://semver.org).
This changelog follows the [Common Changelog](https://common-changelog.org) format, with a few minor tweaks.

<!-- PLEASE READ "Releases" in CONTRIBUTING.md PRIOR TO EDITING THIS FILE -->
<!-- markdownlint-disable MD001 -- notes written in PRs sit below the Unreleased link, with no version header yet -->
<!-- markdownlint-disable MD053 -- duplicate link refs are intentional per-section (for GitHub Releases) -->

[Unreleased]: https://github.com/zhimsel/agentic-project-manager/compare/latest...HEAD
[_UNRELEASED CHANGES_][Unreleased]

## [0.2.0]

> [!WARNING]
> Every project must run `/pm:upgrade` once after updating to this release.
>
> <details>
>
> Until it does, sessions make no project meta changes and `pm check` fails with `pluginVersion`, so checkpoints can't pass.
> Projects without `plugin.version` in `pm.conf` count as 0.1, and below 1.0 every minor release counts as major.
>
> This release changes nothing else a project holds, so the upgrade only records `plugin.version = 0.2` in `pm.conf` (`pm version --record`), in one commit.
>
> </details>

### Changed

- **Breaking:** Compare the installed plugin version with the one `pm.conf` records, in sessions and `pm check` ([#19])
    - _A minor gap suggests `/pm:upgrade` at the next break; a major gap blocks project meta changes until it runs._

### Added

- Record the plugin version a project was last brought up to as `plugin.version` in `pm.conf` ([#19])
- Add the `/pm:upgrade` skill, which updates a project from the release notes since its recorded version ([#19])
- Add `pm version`, which prints the recorded and installed versions and the gap ([#19])
- Add `pm version --record`, which records the installed version ([#19])
- Add the `pluginVersion` check: an error for a major gap, info for a minor one ([#19])

[0.2.0]: https://github.com/zhimsel/agentic-project-manager/releases/tag/v0.2.0
[#19]: https://github.com/zhimsel/agentic-project-manager/pull/19

## [0.1.0]

Initial (beta) release.

[0.1.0]: https://github.com/zhimsel/agentic-project-manager/releases/tag/v0.1.0
