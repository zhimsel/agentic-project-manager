# Release notes

All notable changes to this plugin are recorded in this file as new versions are released.

This plugin is versioned according to [Semantic Versioning](https://semver.org).
This changelog follows the [Common Changelog](https://common-changelog.org) format, with a few minor tweaks.

<!-- PLEASE READ "Releases" in CONTRIBUTING.md PRIOR TO EDITING THIS FILE -->
<!-- markdownlint-disable MD001 -- notes written in PRs sit below the Unreleased link, with no version header yet -->
<!-- markdownlint-disable MD053 -- duplicate link refs are intentional per-section (for GitHub Releases) -->

[Unreleased]: https://github.com/zhimsel/agentic-project-manager/compare/latest...HEAD
[_UNRELEASED CHANGES_][Unreleased]

## [0.2.1]

### Changed

- Say "the _project_ meta", not "the meta", in the core rules and skills ([`c132d68`])

### Fixed

- Read `` `repo:path:22-28,43` `` pointers as the file, and skip paths abbreviated with `...` ([#30])
    - _A project that set `[check "pointers"] level = info` to work around this can drop the setting._
- Don't re-add `.gitignore` lines that an existing rule already covers, in `pm init --keep-existing` ([#29])
- Don't report "before <date>" as a past deadline in `pastDates` ([#31])
- Read `## Branches` cells written as code spans without their backticks ([#32])
- Report an all-digit `hashes` match that no repo has as info, not an error ([#33])
    - _A project that set `[check "hashes"] level = info` for page or account IDs can drop the setting._

[0.2.1]: https://github.com/zhimsel/agentic-project-manager/releases/tag/v0.2.1
[`c132d68`]: https://github.com/zhimsel/agentic-project-manager/commit/c132d68aaa5b579a0967898a3d1c548934b0991f
[`b5449fe`]: https://github.com/zhimsel/agentic-project-manager/commit/b5449feb7f1f5c6391bee5af781847134d5a4e70
[#29]: https://github.com/zhimsel/agentic-project-manager/pull/29
[#30]: https://github.com/zhimsel/agentic-project-manager/pull/30
[#31]: https://github.com/zhimsel/agentic-project-manager/pull/31
[#32]: https://github.com/zhimsel/agentic-project-manager/pull/32
[#33]: https://github.com/zhimsel/agentic-project-manager/pull/33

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

- Record the plugin version a project was last brought up to as `plugin.version` in `pm.conf` ([#19])
- **Breaking:** Compare the installed plugin version with the one `pm.conf` records, in sessions and `pm check` ([#19])
    - _A minor gap suggests `/pm:upgrade` at the next break; a major gap blocks project meta changes until it runs._

### Added

- Add a `/pm:upgrade` skill, which updates a project from the release notes since its recorded version ([#19])
- Add `pm version`, which prints the recorded and installed versions and the gap ([#19])
- Add `pm version --record`, which records the installed version ([#19])
- Add a `pluginVersion` check: an error for a major gap, info for a minor one ([#19])

[0.2.0]: https://github.com/zhimsel/agentic-project-manager/releases/tag/v0.2.0
[#19]: https://github.com/zhimsel/agentic-project-manager/pull/19

## [0.1.0]

Initial (beta) release.

[0.1.0]: https://github.com/zhimsel/agentic-project-manager/releases/tag/v0.1.0
