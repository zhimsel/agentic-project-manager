---
name: upgrade
description: Bring a pm project up to the installed plugin version - read the release notes since the version pm.conf records, work out what they mean for this project (config, rules, overlays, its own skills, pointers from other repos), propose the changes, apply them one commit per step after approval, then record the new version. Use when the session context reports a plugin version gap, after updating the plugin, when pm check flags pluginVersion, or when the user types /pm:upgrade.
---

# upgrade

Usage: `/pm:upgrade`, run from the project meta's root (the directory with `pm.conf`).
The CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below).
Read `.pm/overlays/upgrade.md` first if it exists: the project's additions win over this file.

`pm.conf` records the plugin's `major.minor` this project was last brought up to (`plugin.version`); the release notes between it and the installed version say what changed.
Until this skill records the new version, `pm check` flags a major gap (`pluginVersion`): ignore that one finding while working.
This skill is the exception to the session context's "no project meta changes" during a major gap: closing the gap is its job.

## Start

1. Refuse to start, saying why, while:
   - the project meta has uncommitted changes (`git status --porcelain`), anyone's;
   - a `.gitlock` in the project meta's root belongs to another holder.
2. `pm sync`, so the gap isn't judged on a stale `pm.conf`; if it can't fast-forward, stop and ask the user.
3. `pm version`: the recorded and installed versions, and the gap.
   - No gap: say so and stop.
   - Recorded ahead of installed (someone upgraded the project with a newer plugin): tell the user to update the plugin, and stop.
4. Ask the user to stop other sessions working in the project, or to confirm none are running: moved files break the paths they hold.
   If this session did other work first, suggest running the upgrade in a fresh session instead.

## Work out the changes

1. Read the entries of `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md` newer than the recorded version, up to the installed one, notices included.
   An entry may link to an upgrade doc (`docs/upgrades/<version>.md`) with the longer instructions: read it from `${CLAUDE_PLUGIN_ROOT}`, not the web.
   A `CAUTION` notice may say an older entry was corrected (a mislabeled release): read that entry too, even if it's older than the recorded version, and follow what changed.
   Delegate this to a cheap model only for a long gap, and check its summary against the entries.
2. For each change, decide whether this project must follow it (any breaking change: a `**Breaking:**` bullet, perhaps with a notice explaining it), may want to (new behavior), or can ignore it (fixes).
   Look where it can land, not just where the notes say:
   - `pm.conf`, `AGENTS.md` and the files every session reads: renamed keys, files, directories, and rules the project's own text restates or leans on;
   - `.pm/overlays/<skill>.md` and `.pm/templates/`: an overlay named after a renamed skill is skipped without a word, so it moves with the skill;
   - the project's own skills, scripts and `.gitignore`: paths and `/pm:<name>` calls;
   - other repos in `pm.conf` (default branch and open branches) that point into the project meta;
   - external docs, where `features.externalDocs` is set.
3. Plan the edits with care for prose:
   - match paths on boundaries, not bare substrings (a rename of `projects/` must not touch a tool's own `~/.claude/projects/`);
   - skip or flag lines that already name both the old and the new form, and lines describing the change itself;
   - leave history (done tasks, decision reasons, background files) in its old words: ask the user which files are history if unsure;
   - move whole directories with the filesystem, not git alone, so ignored files (`raw/`) move with them;
   - rename a heading and every link to its anchor together.
4. **Propose** the plan to the user: one step per commit, each with its reason and the release note it follows.
   List apart from the project meta's commits, since this session doesn't make them:
   - per-machine steps every clone of the project meta needs (ignored files to move, local config);
   - edits in other repos, made under `pm push-policy`, or handed to the workstream that owns the branch;
   - external doc changes, listed for whoever keeps those docs.
   Also list the optional changes from minor releases, for the user to pick.

Wait for the user's approval; a step they decline goes in the report as not done.

## Apply

1. `pm lock .` before the first change; release it with `pm unlock .` when done, even on failure.
2. Make each approved step as one commit; if a step turns out different from the plan, stop and ask.
3. Run `pm check` (and `pm check --facts` if the plan touched branches or pointers) until it passes apart from `pluginVersion`; fix what the upgrade broke, each fix its own commit.
4. Only then `pm version --record`, and commit `pm.conf` on its own (`Upgrade to pm <version>`); `pm check` must now print `check: OK`.
5. Push as `meta.push` in `pm.conf` allows.

## Report

In about 10 lines:

- the version the project moved from and to, and the commits;
- the steps the user declined, and the optional changes left for later;
- per-machine steps and edits in other repos or docs, with who does them;
- which running sessions must restart or run the `refresh` skill;
- that collaborators need the same plugin version before their next session in the project.

A release whose notes didn't say enough to plan an upgrade is a lesson for the plugin: record it as the core rules say ("Skills improve themselves").
