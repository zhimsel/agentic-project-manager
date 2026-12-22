# Adopting an existing project

`/pm:adopt` converts a project that already keeps its own status, decision or handoff files (and perhaps its own skills, hooks or check scripts) into the layout `/pm:init` creates.
It changes nothing in the project until you approve a written plan, and then commits one step at a time, each after your OK.

Install the plugin first ([Getting started](getting-started.md#install)), then start Claude Code in the project's meta directory and run `/pm:adopt`.

> [!NOTE]
> <u>**Choosing a model to run the adoption session with**</u>
>
> Adoption is mostly judgment: where each rule, skill and check belongs, which ones overlap, and what can go.
> The quality of the survey and plan set the quality of everything after them; the conversion steps are mostly mechanical.
>
> Use a model that is capable of solid reasoning, at higher-than-normal effort, for the whole `/pm:adopt` session.
> The `adopt` skill already hands bulk reading to a cheaper model, so there's no need to switch models for different steps.
> Increase effort only if the plan comes out shallow (files mapped without a reason, or rules dropped without saying where they went).
>
> **Recommendation**: with Claude, use Opus 5.5 on high effort (or Fable if you're feeling spendy or have a _very_ complex or nuanced project).

> [!TIP]
> Start a fresh session for the `/pm:adopt` skill: the survey reads a lot, and unrelated context leaves less room for it.

## Rolling back

Adoption stays reversible until you confirm the finished result:

- In a git repo, the old state gets a local tag (`pm-pre-adopt`, or `pm-pre-adopt-<n>` if that's taken), and nothing is pushed until you confirm, so rolling back is `git reset --hard pm-pre-adopt`.
- Files git doesn't track (ignored files, the tool's memory) are backed up into the [working directory](#1-working-directory) (see below) before they change.
- In a directory that isn't a git repo, the skill warns you first and waits until you confirm you've backed the directory up, or that you accept the risk.

## 1. Working directory

Before it writes anything, the skill asks where its working files (the draft plan, backups of files git doesn't track) should go, and waits for your answer:

- the default, `.pm/adopt/` inside the project, kept out of git through `.git/info/exclude` (local, never committed), so nothing sensitive leaves the project;
- or any other directory you name.

`pm adopt --plan` prints where the draft goes by default.

## 2. Survey

The skill runs `pm adopt --survey`, which reports, read-only:

- the git state (branch, upstream, linked worktree, uncommitted files);
- which parts of the pm layout exist and what else is at the top level;
- the project's own skills, numbered decisions, and old-style lines the checks would flag;
- every check, as it would run today.

It then reads what the survey points at (instruction files, dashboards, a few READMEs, skills, scripts, hooks), and finds every repo, branch and worktree the project uses.

A later session resumes from it instead of surveying again.

## 3. Interview

It asks only what the survey didn't settle, one question at a time, each with a recommended answer: the same questions as `/pm:init` (name, owner, where the project meta lives, repos, external docs).

## 4. Plan and go-ahead

The plan maps each existing file to its new place, or lists it as dropped and why, and lists the steps, one commit each.

The project's pre-existing rules/skills/etc (if any) _will_ naturally be loaded while it converts; some may contradict pm's core rules (when to push, how to commit, where handoffs go).
The plan lists each of those under "Conflicts" with a recommendation, and you decide each one: keep yours (in `AGENTS.md`, which wins over the core rules), take pm's, or merge them.
Until you confirm the result, the adopt skill's own rules win on committing, pushing, tagging and branching.

The usual order:

1. Commit the old state as it is, if it isn't committed, and tag it.
2. Move the plan into the project as `.pm/adopt-plan.md`.
3. Create the pm files beside the old ones, with the repos and check levels in `pm.conf`.
4. Rules.
5. Enable the plugin and confirm a fresh session loads it; then skills, overlays, hooks and check scripts.
6. Decisions.
7. Workstreams, dashboard and `TODO.md` together.
8. Reference files, memory, external docs.
9. Delete the plan.

Nothing changes until you approve the plan.
Changes to it go into the plan first.

## 5. Convert

For each step, the skill makes the change, runs `pm check`, shows you a summary, and commits only after your OK.
Checks the project can't pass yet are set to `level = info`, each with a task to tighten it later, so adoption needn't be a single big rewrite.

## 6. Finish

`pm check --facts` passes, apart from the relaxed checks.
The skill reports what changed and how to roll back, and asks you to confirm the result; only then does it push.
Restart or clear any session still running on the old system, so none of them follow the old rules.
