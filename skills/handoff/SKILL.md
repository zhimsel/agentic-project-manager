---
name: handoff
description: Get a pm session ready for the user to compact or clear it - record a checkpoint in the project files, make sure nothing lives only in the conversation (uncommitted or unpushed work, open questions, promises, lessons), then say which of compact or clear fits; after a compaction, reread what the session works from. Use at natural break points between major tasks in a project or coordinator session, when the user says "prepare for compaction", "compact point" or "get ready to clear", or types /pm:handoff.
---

# handoff

Read `.pm/overlays/handoff.md` first if it exists: the project's additions win over this file.

A compaction keeps a summary and a clear keeps nothing, so before either, everything the session needs must be in files.
The session can't compact or clear itself: it gets ready, and the user does it.

## When to suggest it

Suggest it in one line at the end of a report, naming which fits, when all of these hold:

- a distinct major task is finished, committed and reported (a milestone, a deploy verified, a design written);
- nothing is half done: no partial edit, no plan under discussion, no question waiting on an answer, no live change in progress;
- the savings are worth the detail lost: the next task doesn't build on this stretch's working detail, and the context is actually large.
  Mid-series (the next of several similar items reuses this one's patterns), wait for the end of the series or a change of topic.

**Compact** within one stream of work.
**Clear** at a milestone boundary, after about 3–4 compactions, after big rule changes, or when switching to a task this context doesn't help.

Never right before a delicate step (a deploy, a cutover, a wipe), where the detail in context matters.
Don't run the steps below unless the user takes the suggestion or asks; suggest at most once per break point.

## Prepare

1. **Checkpoint:** a workstream session runs the `workstream` skill's checkpoint; the coordinator updates `STATUS.md` and any README it changed.
   The snapshot must name the next step, so a fresh session can resume from it.
2. **Nothing only in context.** Run `${CLAUDE_PLUGIN_ROOT}/scripts/pm dirty` for the project meta; in each code repo and worktree the session touched, check `git status --short` and `git log @{upstream}..`:
   - Uncommitted or unpushed work: commit and push it as the project's rules allow, or name it in the handoff snapshot and to the user.
     Others' uncommitted changes: leave them, and mention them only if they matter.
   - Open questions, promises ("I'll check X after Y"), running background jobs and watched things: into the handoff snapshot or the README's tasks.
   - Lessons and corrections from this stretch: an overlay, `AGENTS.md`, or the core rules' self-improvement path, not the tool's memory.
   - Permissions granted in conversation (root, a push) don't survive: say so.
3. **Report** in at most 5 lines: what's recorded where (commits), what's left open, and which fits: compact, or clear and resume with `/pm:workstream <name>` or `/pm:coordinator`.

## After a compaction

Before acting on the next request, reread `AGENTS.md`, `STATUS.md` and the session's workstream README (its handoff snapshot).
Trust those files over the summary where they differ.
