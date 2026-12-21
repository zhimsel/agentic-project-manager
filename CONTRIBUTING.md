# Contributing

Rules for working on this repo are in [AGENTS.md](AGENTS.md); the design is in [docs/design.md](docs/design.md).
Run `just setup` once, then `just test` and `just lint`.

## Releases

Releases are driven by [`CHANGELOG.md`](CHANGELOG.md): a PR that adds a new version entry and carries the `type:release` label publishes that version when it merges.

### PR labels

Every PR needs at least one `type:*` label or `skip-changelog` (the `Labels / Type` check enforces it).
The labels are defined in [`.github/labels.yaml`](.github/labels.yaml) and synced by the "Create PR labels" workflow.

| Label             | Meaning                                                                                  |
| ----------------- | ---------------------------------------------------------------------------------------- |
| `type:addition`   | New feature or functionality: minor bump.                                                |
| `type:change`     | Change to existing functionality: minor bump.                                            |
| `type:removal`    | Removed functionality: minor bump, or major if it breaks users.                          |
| `type:fix`        | Bug fix: patch bump.                                                                     |
| `breaking-change` | Not backwards compatible, whatever the `type:*`: major bump.                             |
| `type:release`    | The PR adds a changelog entry; merging it releases that version.                         |
| `skip-changelog`  | Not user-facing: no release notes, no version of its own.                                |
| `maintenance`     | Dependencies, CI, formatting: informational, doesn't affect the notes.                   |

> [!WARNING]
> While the version is `0.x`, a breaking change bumps the minor version (projects treat it as major).

### Drafting a release

1. Read every PR merged since the last release (the "Unreleased changes" link in `CHANGELOG.md` shows the commits) and pick the new version from their labels, as "Releases" in the [README](README.md#releases) defines each bump: projects act on the bump alone.
2. Add an entry for it at the top of `CHANGELOG.md`, below the `Unreleased` link, in the format below, folding in any notes PRs left there: give them the header, categories and PR links.
3. Set `version` in `.claude-plugin/plugin.json` to the same version.
   Plugin updates reach users only when that field changes.
   `.claude-plugin/marketplace.json` must not repeat it.
4. Open the PR titled `Release X.Y.Z`, with the `type:release` label.

The `Release / Validate` check and the unit tests then verify the entry, its link definitions, that the version is new and higher than the last, and that `plugin.json` agrees.

### Notes in a PR

A PR with complex changes or non-obvious release notes may write them itself, below the `Unreleased` link in `CHANGELOG.md`, in the format below but without the `## [X.Y.Z]` header.
The changelog check accepts only version headers, so the release adds it; `CHANGELOG.md` turns off markdownlint's heading-increment rule (MD001) for the category headings that sit under the title until then.
Leave out links to the PR itself and their definitions: the PR that merges may not be the one that wrote them.
Links elsewhere (other repos, upstream issues) are fine.
The release adds the header and the PR links.

### Formatting the release notes

The changelog follows [Common Changelog](https://common-changelog.org), with these differences:

- No dates in headers.
- Authors aren't required.
- A notice (`> [!WARNING]`) shows one or two lines; fold the rest into a `<details>` block inside it.

Also:

- The header is a link reference: `## [X.Y.Z]`, with `[X.Y.Z]: https://github.com/zhimsel/agentic-project-manager/releases/tag/vX.Y.Z` at the bottom of the entry.
- Put link definitions at the bottom of each entry, not inline.
  The GitHub release body is only that entry, so every entry repeats the definitions it uses (hence the disabled MD053).
- A PR needn't be one bullet: combine PRs for one change, split a PR with several.
  Link a single change to its commit as `pull/N/commits/SHA`, not `commit/SHA`.
- Write each bullet in the imperative, so it reads without context.
- Keep each bullet about as long as a commit subject.
  Extra info (reasons, explanation) goes on italic sub-bullets, kept to a minimum: readers can open the PR or commit for more.
- Prefix every breaking change's bullet with `**Breaking:**`, even when it also has a notice; the notice at the top is for one that needs more explaining.
- Detail only `/pm:upgrade` needs goes in a notice at the top, a collapsed `<details>` block at the bottom of the entry, or an upgrade doc (below).

Projects update themselves against releases of this plugin with `/pm:upgrade`, which works out what a project can/must change from these notes alone.
So a breaking change that projects **must** update against (in a major release) says, in its bullet, a notice, a `<details>` block or an upgrade doc:

- what a project must change, old name to new: directories, files, `pm.conf` keys, skills, template and overlay names;
- where else the old form may appear: the project's own skills and scripts, `.gitignore`, other repos and external docs that point into the project meta;
- what to leave alone: history, and text that describes the old form;
- any step each machine takes separately, such as moving ignored files on every clone.

A minor release's notes say what a project may want to adopt, and how.

Upgrade instructions too long for a notice, even folded in `<details>` (more than a few paragraphs), go in an upgrade doc, `docs/upgrades/X.Y.Z.md`, for a release of any size.
Each release decides whether it needs one and what goes in it; the entry links to it when it exists.
Link it at the release's tag (`https://github.com/zhimsel/agentic-project-manager/blob/vX.Y.Z/docs/upgrades/X.Y.Z.md`): the GitHub release body can't resolve a relative link, and the upgrade skill reads the same path from the installed plugin.
Never move or delete an upgrade doc: an installed plugin has no git history, and a project may skip several releases.

A release later found to be mislabeled (a patch that needed a minor, a minor that broke projects) can't be re-tagged, and projects that already took it won't see a gap for it again.
So fix its entry in `CHANGELOG.md` (a notice, corrected wording), and edit its GitHub release to match.
Then the next release opens with a `> [!CAUTION]` notice pointing to the corrected entry, with a collapsed diff of what changed there.
That release must be at least a minor, since a patch never runs `/pm:upgrade` and the correction would reach no project; it's a major if the mislabeled release should have been one.

### What the release does

The "Release: tag and publish" workflow runs on every push to `main` that changes `CHANGELOG.md`.
If the newest entry's version has no tag yet, as when a release PR merges, it:

1. Pushes `vX.Y.Z` (never moved once pushed), and moves `vX.Y`, `vX` and `latest` to the same commit.
2. Publishes a GitHub release from the entry.

It pushes the tags with a deploy key, since the "Release tags" ruleset lets deploy keys create and move them but not `GITHUB_TOKEN`.
The key is the `RELEASE_DEPLOY_KEY` secret in the `release` environment, which only `main` may use.
To replace it:

1. Generate a key pair with `ssh-keygen -t ed25519`.
2. Add the public key as a deploy key with write access, and remove the old one.
3. Store the private key with `gh secret set RELEASE_DEPLOY_KEY --env release`.
4. Delete the local copies.

If the workflow fails, fix the cause and run it by hand from `main`, naming the commit to release (its newest changelog entry is the version): `gh workflow run release.yaml --ref main -f ref=<commit>`.
A run whose `vX.Y.Z` tag already went out keeps that tag, as long as it's on the same commit; if the GitHub release exists too, there's nothing left to do.

Backports are done by hand: cherry-pick onto the old line and push only a new `vX.Y.Z`; never move `latest` or the tracking tags backwards.
The workflow refuses a version older than the newest release for that reason.
