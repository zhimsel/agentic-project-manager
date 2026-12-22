---
name: init
description: Create a new pm project - interview the user, create the project meta skeleton (pm.conf, AGENTS.md, STATUS.md, DECISIONS.md, TODO.md), commit it, and set up the first workstream. Use when the user wants to start managing a project with pm, set up project meta for a multi-repo effort, or types /pm:init. Not for a project that already keeps its own status or decision files (that's /pm:adopt).
---

# init

Creates a project meta.
The CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below).

## 1. Interview

Ask the user, one question at a time, offering a recommended answer where there is one:

1. **Name:** a short name for the project (default: the directory's name).
2. **Owner:** their handle (used in "Waiting on" lists) and display name.
3. **Meta home:** `separate` (recommended: the project meta is its own repo, sessions start in it) or `branch` (an unrelated branch of the main code repo, worth it only when one repo dominates).
4. **Directory:** where the project meta goes; for `branch`, the worktree beside the code repo.
5. **Repos:** first the list of code repos the project touches, with a few words on what each holds.
   Then, one repo at a time: its default branch, whether sessions may push it (ask first, push freely, or never) and any branches that differ (`main` stricter than the rest, say), and where its clone is on this machine (look where the user's own instructions say clones live, or ask).
   Ask in plain words, never in config syntax ("ask before pushing `main`", not `pushBranch = main ask`); turning the answers into `pm.conf` is this skill's job.
6. **External docs:** whether people read the project's state somewhere outside the project meta (a notes vault, a wiki) that should be kept current.
   If yes, ask where they live and how they're edited.
7. **Goals:** what the project is for and what "done" looks like, in a few lines.

If the directory already holds project files (`STATUS.md`, `DECISIONS.md`, `AGENTS.md` or similar), stop: that's a conversion, for the `adopt` skill (`/pm:adopt`).

## 2. Create

1. Run `pm init <dir> --name <name> --person <handle> --person-name "<name>" --mode <mode>`; it prints the files it wrote.
   It refuses to overwrite existing files, except that an existing `.gitignore` gains the lines pm needs.
2. Repos: for each, `git config -f <dir>/pm.conf repo.<name>.defaultBranch <branch>` and `repo.<name>.push <policy>`, plus `git config -f <dir>/pm.conf --add repo.<name>.pushBranch '<glob> <policy>'` per differing branch pattern, most specific first; for each clone found, `git config -f <dir>/pm.local.conf repo.<name>.path <full path>`.
   If the user's own instructions don't say where clones usually live, propose a line for them (don't edit them).
3. External docs: `git config -f <dir>/pm.conf features.externalDocs true`, and write where they live and how they're edited into `.pm/overlays/coordinator.md`.
   If the user's agent tool doesn't load `AGENTS.md` (an old version, or a setting turned off), tell them how to update it or turn the setting on; add a tool-specific instructions file that imports `AGENTS.md` only if they can't.
4. Fill `AGENTS.md`'s Context, Goals and Repos from the interview; leave the rest for the user.
5. Run `pm check <dir>`; it must print `check: OK`.

## 3. Commit

1. Show the user the files, and ask for a go-ahead before the first commit.
2. `git init` if `<dir>` isn't a repo yet (for `branch`, create the orphan branch and its worktree instead, with the user's OK).
3. Commit everything except `pm.local.conf` (it's gitignored: machine-local settings).
   Push only if the user asks, or once they've said the project meta may be pushed without asking (`meta.push` in `pm.conf`).

## 4. First workstream

Offer to create the first workstream:

1. Copy `${CLAUDE_PLUGIN_ROOT}/templates/workstream/README.md` to `workstreams/<name>/README.md`, fill in what the user said, and replace or delete every `<...>` placeholder (the template's example lines included).
2. Add its row to `STATUS.md`'s Workstreams table (or Ideas, for status `idea`), linked as `[<name>](workstreams/<name>/README.md)`.
3. Run `pm check`, then commit.
