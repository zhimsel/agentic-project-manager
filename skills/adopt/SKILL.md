---
name: adopt
description: Convert an existing project (its own status, decision, notes or rules files, skills and check scripts) into a pm project - agree where its working files go (default .pm/adopt/), survey it read-only, record a mapping and step plan, get the user's go-ahead, then convert it one approved commit at a time until pm check is clean. Resumes from that plan in a later session. Use when the user wants to bring an existing project under pm, convert ad-hoc project notes or a home-grown project system, or types /pm:adopt. For a project with no meta yet, use /pm:init.
---

# adopt

Converts an existing project into a pm project (the layout `pm init` creates).
The CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below); `<dir>` is the project meta's directory.

**Read-only until approved.** Before the go-ahead, nothing in `<dir>` changes except the working directory the user chose (1. Working directory): the draft plan and backups.
Never write, stage or commit anything else in `<dir>` (the old state, the approved plan, any step) without the user's explicit OK; one OK covers the steps it names, not later ones.

**Reversible until confirmed.** Nothing is pushed until the user confirms the finished result (7. Finish), so rolling back stays local.
If `<dir>` isn't a git repo, warn the user before anything changes that the conversion rewrites and deletes files, ask them to back up the directory first, and go on only once they confirm they have, or that they accept the risk; record which in the plan's "Rollback".
Before the conversion changes a file git doesn't track (an ignored file, the tool's memory), back it up into the working directory.

**The project's old rules stay loaded** in this session, and may disagree with the core rules or this skill.
Until the user confirms the result, this skill wins on committing, pushing, tagging and branching in `<dir>`; raise every other disagreement with the user (the plan's `## Conflicts`) rather than following either side.

## 1. Working directory

Before writing any file, ask the user where adopt's working files (the draft plan, backups of untracked files) go, and wait for the answer:

- the default, `<dir>/.pm/adopt/` (`pm adopt --plan <dir>` prints the draft's path there), kept out of git by a line in the file `git rev-parse --git-path info/exclude` names (never `.gitignore`; in a directory without git, add it right after `git init`, before the first commit);
- or another directory they name, outside git's reach or excluded the same way.

Record the answer in the plan's "Working directory".
Delegated sessions (survey reading, audits) write their reports there too, never to a session's scratch or temporary directory: those can vanish mid-run, and a later session resumes from these files.
Resuming: look for the draft in the default directory; if it isn't there, ask whether it's somewhere else before surveying again.

## 2. Resume or survey

- If `<dir>/.pm/adopt-plan.md` exists (the plan after approval), or else the draft in the working directory, resume from it: read it, compare its "Surveyed at" commit with `git log` and `git status` in `<dir>`, and re-survey only the paths that changed since.
  Its `## Steps` checklist says where to continue; an unticked step whose commit exists in `git log` was done but not ticked.
- Otherwise run `pm adopt --survey <dir>`: git state, the layout's gaps, the project's own skills, numbered decisions, branches listed in prose, and every check as it would run once adopted.
  Then read what it points at, delegating bulk reading to a cheap model: the instructions files, the dashboard and decision files, a few workstream READMEs (and any long running logs), the project's skills, check scripts and hooks in the tool's project config, and the tool's memory for this directory.
  Find every repo, branch and worktree the project touches.
- Copy `${CLAUDE_PLUGIN_ROOT}/templates/adopt-plan.md` to the draft plan in the working directory (create it, and the exclude line for the default), paste the survey and what reading found into `## Survey`, and fill "Surveyed at".
  Update the plan as each later section is settled, so a session that stops can resume from it.

## 3. Interview

Ask, one question at a time, only what the survey didn't settle, offering the survey's answer as the recommendation: the questions in `${CLAUDE_PLUGIN_ROOT}/skills/init/SKILL.md` ("Interview"): name, owner, meta mode (a linked worktree of a code repo suggests `branch`), repos (the list first, then each repo's settings, in plain words), external docs.
Record the answers in the plan's `## Answers`; conversion step (3) writes the repos as `/pm:init` does, clone paths included.

## 4. Mapping and steps

Fill the plan's `## Mapping` (one row per existing artifact), `## Dropped` and `## Steps`:

- **Rules:**
    - The instructions file's project rules become `AGENTS.md`; add a tool-specific instructions file that imports it only if a fresh session shows the tool doesn't load `AGENTS.md` (current versions do).
    - Drop rules that `${CLAUDE_PLUGIN_ROOT}/rules/core.md` already covers, but only where it says the same thing: keep the parts it doesn't (scope, examples, who does what) in `AGENTS.md`, and list each dropped rule in its own words under `## Dropped`.
    - One domain's procedure goes to that skill's overlay or a workstream README.
    - Machine or personal preferences go to the user's own instructions (propose the text; don't edit them).
- **Conflicts:** an old rule that contradicts the core rules or this skill (rather than repeating or extending them) goes under `## Conflicts`, with both texts and a recommendation: keep the project's (in `AGENTS.md` or an overlay, which win over the core rules), take pm's, or merge them; the user decides them at the go-ahead.
- **Skills:** for a project skill doing a pm skill's job (by name or by job: a per-workstream session skill is `workstream`, a review of the system itself is `self-review`), diff it against the pm skill; its project-specific parts become `.pm/overlays/<skill>.md`, the rest is dropped with the skill.
  Domain skills stay; the plugin-root variable isn't set in them, so point one at the matching pm skill rather than at `pm` itself.
  Rewrite every invocation of an old skill in the project meta (`/<old name>`) to the pm skill that replaces it.
  Skill changelogs are dropped (git keeps them); a review skill's last run date goes to `.pm/self-review-log.md`.
- **Checks and hooks:** a check script gives way to `pm check`; map each of its checks by name to the `pm check` check that covers it, or list it under `## Dropped`, and keep the script for those, or record a lesson upstream (core rules, "Skills improve themselves").
  Hooks that duplicate the plugin's (session start, pre-compact, git lock) are removed.
- **Decisions:** numbered entries become named ones (`### <short name>`, with `**Last changed:** <date>` on the line under it) with a matching index; every citation of a number in the project meta becomes the name; if the project still uses other IDs (steps, review items), set `check.bareIds.pattern` in `pm.conf` so none is cited alone.
  Citations in code repos (comments, docs) are listed for the user; change them only with their OK, on a branch.
  Notes found to contradict a decision (while renaming citations or folding) aren't fixed in the conversion: list them under the plan's `## For a prune`, for a `/pm:prune` pass afterwards.
  A superseded decision is folded into the one that replaced it.
  For each fold, find out whether the superseding decision is built yet, in the repos or the live system, not only in the project meta's prose; if it isn't, the folded entry says so (the old state still runs, the new one is the target).
  Keep each statement's tense when merging: a target stays a target; check claims of current state against the repos.
- **Workstreams:** each workstream becomes `workstreams/<name>/README.md` with the template's sections; running logs become a handoff snapshot, after moving lasting facts into Decisions, Tasks or topic files; prose branch lists become `## Branches` tables (check them against `git worktree list` and the remotes).
  A local workstream template becomes `.pm/templates/workstream/README.md`.
- **Dashboard and TODO:** `STATUS.md` in the template's shape, "Waiting on" lines as `- <workstream>: <handle>: <what>`, one ask per line.
  A README's `**Waiting on <someone>:**` line becomes `**Waiting on:**`; READMEs and `STATUS.md` change in one commit, since the `waitingOn` check compares them.
- **Reference:** shared reference moves to `reference/` only if nothing outside the project meta links into it; otherwise it stays, listed in `AGENTS.md`'s "Where to look".
- **Memory:** promoted into the project meta, then deleted once the conversion lands.
- **Checks still failing:** set to `level = info` in `pm.conf` for now, each with a task to tighten it later (gradual adoption).
  The survey leaves out the `--facts` checks (they need the repos in `pm.conf`): settle their levels after step 3.
- **The plugin itself:** enabled for the project on every machine and for every person that works on it (the tool's plugin settings), before any old skill goes.

Steps, one commit each, in this order unless the project needs another:

1. The old state committed as is, if anything is uncommitted (ask whose changes they are; `git init` first if `<dir>` isn't a repo), then a local tag on it, `pm-pre-adopt` (or the next free `pm-pre-adopt-<n>`), never pushed: the rollback point.
2. The plan, moved from the draft into `<dir>/.pm/adopt-plan.md` (delete the draft).
3. `pm init <dir> --keep-existing` with the answers, plus repos and check levels in `pm.conf`, then `pm check --facts` and levels for what it finds.
4. Rules.
5. The plugin enabled and a fresh session shown to load its skills (a throwaway non-interactive test session, on a cheap model at low effort, with its skill tool allowed, or it can't list them), then skills, overlays, hooks and check scripts.
6. Decisions.
7. Workstreams, dashboard and TODO, together.
8. Reference, memory and external docs.
9. Delete the plan.

## 5. Go-ahead

Show the user the plan's mapping, what's dropped, the conflicts, and the steps.
Show the conflicts as one table with a recommendation each, and ask which they'd decide differently, rather than asking about them one at a time; record each decision in the table.
Ask for the go-ahead; record who gave it and when in "Approved".
Changes they ask for go into the plan first.

## 6. Convert

For each step: make the change, run `pm check <dir>` (steps 3 on) and fix what that step owns, show the diff summary, and commit only after the user's OK, ticking the step in the plan in the same commit.
Run the commit as its own command once `pm check` has passed, never chained after it: a chained commit lands even when the check fails.
A fix to an earlier step is a `fixup!` commit that touches only files its target commit changed; anything else is a separate commit, so a later autosquash applies cleanly.
Don't push, even where `meta.push` or an old rule allows it: a pushed step turns a rollback into a force-push.
If the user asks to push before Finish, say that first.

## 7. Finish

1. Audit, delegated to independent sessions on a strong model that didn't do the conversion, each comparing the rollback point with the result; fix what they find, each fix a step with the user's OK:
   - rules: every old rule classified as kept, covered by the core rules or a pm skill, changed, or lost;
   - decisions: every renamed or folded decision checked for lost clauses and for claims of current state that aren't true.
2. `pm check --facts <dir>` prints `check: OK`, with relaxed checks listed as tasks.
3. Report: what changed, what was dropped, what's left to tighten, and how to roll back (`git reset --hard <tag>`, then restore the backed-up untracked files).
4. Ask the user to confirm the result.
   Only then push (as `meta.push` allows, or if they ask) and delete the working directory and its exclude line; the tag stays, local.
5. If `## For a prune` lists anything, suggest a `/pm:prune` pass with that list, before the working directory goes; if the user wants it later, copy the list into `TODO.md` first.
6. Tell the user to restart sessions that run on the old system (clear them), since their loaded rules and skills are gone.
7. If this skill proved wrong or missing something, fix it as the core rules say ("Skills improve themselves").
