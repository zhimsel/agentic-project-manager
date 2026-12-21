---
name: release-notes
description: Write or review this plugin's release notes (CHANGELOG.md entries) so that /pm:upgrade can bring every project up to the release from the notes alone - pick the version bump, say exactly what a project must or may change, and leave out what no project needs. Use when drafting a release PR, adding notes to the Unreleased entry in a user-facing PR, choosing a version number, or reviewing a changelog entry.
---

# release-notes

Read "Releases" in `CONTRIBUTING.md` first: it has the process, the labels and the format.
This skill adds what those rules exist for, and the checks that make an upgrade go smoothly.
Notes written in a PR follow "Notes in a PR" there: no version header, no links to the PR itself.

## Who reads the notes

Two distinct entities consume the release notes, in slightly different ways:

- Humans, possibly on the GitHub releases (one entry at a time, so each entry repeats its own link definitions).
  They skim: short bullets, one- or two-line notices, and the PR or commit when they want more.
- `/pm:upgrade` (`skills/upgrade/SKILL.md`), running in a project: it reads the entries between the version the project records and the installed one, and plans that project's changes from them alone.
  It knows nothing of this repo's PRs, design discussions or commits: an installed plugin has no git history, only the files of its version.
  An instruction that lives only in a PR description, a commit or `docs/design.md` never reaches a project.

## Pick the bump first

Projects act on the version number before anyone reads a note (README, "Releases"):

- **Patch:** sessions say nothing and the upgrade skill never runs, so a patch entry must not hold any changes that a project must act against.
  If a fix needs a project change, it isn't a patch.
- **Minor:** sessions suggest `/pm:upgrade` at the next break; the notes say what a project may/should adopt, and how.
  Changes to layout, process, etc that are "backwards compatible" (i.e. won't break the project if applied only in one session to one workstream) can be in a minor release.
- **Major:** sessions stop changing the project meta until `/pm:upgrade` runs; the notes must say everything a project has to change.
- **While 0.x, every minor release is treated as major:** write its notes to the major standard, even if nothing in it breaks.

A change is breaking only if a project that doesn't act on it right away breaks or runs into trouble: a directory or `pm.conf` key the CLI now looks for under a new name, a core rule that projects' own files now contradict.
Not every rename or rule change is breaking: one a project can take up later, or one workstream at a time, fits a minor release.
Decide it for each release, and discuss it with the releaser.
The `breaking-change` label marks those PRs; check the unlabeled ones too, since a skill rename is easy to miss.

## Project requires immediate upgrade (breaking changes, major release)

Every breaking change gets a bullet prefixed `**Breaking:**`, whether or not it also has a notice.
A notice at the top is for one that needs more explaining than its bullet: it shows one or two lines and folds the rest into `<details>`.
Non-notice details that only the upgrade skill needs can also go in a `<details><summary>...` block at the bottom of the entry, or an upgrade doc (below).
Between them, each breaking change gives as much of this as applies:

- the old and new form, literally and in backticks: paths, file names, `pm.conf` keys, `/pm:<skill>` names, headings, so the upgrade skill can search for them;
- where the old form may appear in a project: `pm.conf`, `AGENTS.md`, `.pm/overlays/<skill>.md` (an overlay for a renamed skill is skipped without a word), `.pm/templates/`, the project's own skills and scripts, `.gitignore`, other repos and external docs that point into the project meta;
- what to leave alone: history (done tasks, decision reasons, background files), and text describing the old form;
- for a rule change, the old wording or its gist, so restatements in a project's `AGENTS.md` and overlays can be found;
- for a template change, whether files already made from it change too, or only new ones;
- steps each machine takes separately (ignored files such as `raw/` to move on every clone, local config), and the order steps must run in when one depends on another;
- how to tell it's done: the `pm check` finding that flags the old form, if one does.

- Don't list what reaches projects by itself: core rules, skills, the CLI and default templates update with the plugin.
- Only the project's own files need a project change.

## Line items (any release)

- Keep each bullet short; what a project would change to adopt it (a `pm.conf` key and its value, an overlay to drop or simplify) goes on an italic sub-bullet, or in the `<details>` block at the bottom when it's longer.
- A bullet with no project action is fine; the upgrade skill then has nothing to propose for it.
- A change to what a project holds (a new `pm.conf` key, a file it now keeps) goes under `### Changed`, next to the change that uses it; `### Added` is for new skills, commands and checks.
- Introduce a new skill or check with "a", not "the" (`Add a /pm:upgrade skill`): the reader hasn't met it yet.

## Upgrade docs

- When the instructions outgrow a notice, even folded into `<details>` (more than a few paragraphs), move them to `docs/upgrades/X.Y.Z.md`, for a release of any size.
- A breaking change that fits in one line or one notice needs none.
- Shape each one to its release: no fixed sections; the checklist above says what it must cover.
- The entry keeps a short notice for people (what changed, that `/pm:upgrade` handles it) and links the doc at the release's tag, as `CONTRIBUTING.md` says.
- Never move or delete one: a project may skip several releases, and reads them all from its installed plugin.

## Mislabeled releases (incorrect version bumps)

If an earlier release turns out to have increased the version number incorrectly:

1. Adjust the previous release in CHANGELOG.md (the matching GitHub `release` will need to be updated directly to match), adding a notice, adjusting wording, whatever it is.
2. Add a `CAUTION` notice in the next release to notify users (and the `upgrade` skill) it needs to look at the older release for a new notice; include a collapsed diff of what was changed in the old release.
3. The next release must be at least a minor, since patch releases never run the `upgrade` skill and the correction would reach no project; make it a major if the old release should have been one (to match the "retroactive" bump of the old release).

_Notes on the old entry alone won't reach any projects that already took it._

## What to leave out

- Changes that aren't user-facing (consumer projects are users): tests, CI, the repo's own docs and tooling (their PRs often carry `skip-changelog` or `maintenance`).
  Refactors stay in, in case one brings a bug with it.
- Design reasons and history: link the PR for those, but never make a bullet depend on it.
- Development-mode notes: dev mode loads the working tree, and its users migrate by hand.
- Employer or internal names (the repo is public).

## Check the entry

1. Read only the new entry, as the upgrade skill would, with no other context: could it plan every required change in an unfamiliar project from it?
2. Every old name and new name is exact and in backticks; every breaking change has a `**Breaking:**` bullet, notice or not, and anything longer than a line sits in a notice, a `<details>` block or the upgrade doc; a doc that exists is linked from the entry.
3. Common Changelog categories (`### Changed`, `### Added`, `### Removed`, `### Fixed`); bullets about as long as a commit subject, extra info on italic sub-bullets and kept to a minimum; visible notice text one or two lines.
4. The bump matches the content: nothing in a patch needs project action; every required change is in a major (0.x: minor).
5. For a release with required changes, try it: in a scratch project made by the previous release's `pm init` (a worktree at its tag), apply the change it describes, then run `/pm:upgrade` with this checkout as the plugin and compare its plan with what the release needs.
   A gap in that plan is a gap in the notes.
6. `just lint` passes; on the release PR, the `Release / Validate` check verifies the entry's format and version.

## Improve this skill

This skill learns from every release:

- In each release PR, once the releaser has reviewed the notes, compare the draft with what they changed and any feedback they gave.
- Update this skill to match, in the same PR, so the next release starts from what this one taught.
- Do the same when notes written in a PR get reworked at release time.
