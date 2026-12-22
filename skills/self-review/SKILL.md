---
name: self-review
description: Review a pm project's own management system (AGENTS.md, STATUS.md, DECISIONS.md, READMEs, overlays, the pm checks and core rules as this project uses them) and suggest improvements ranked by accuracy, then token efficiency, then agent-friendliness, then human-friendliness; apply them after a go-ahead. Use when the user asks to review, audit or improve the project's process or meta ("how could this work better"), every week or two, or types /pm:self-review. Not a review of the code the project produces. Not for one workstream's content (the workstream skill) or routine tidying (the prune skill).
---

# self-review

Run from the project meta's root, as the coordinator; the CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below).
Read `.pm/overlays/self-review.md` first if it exists: the project's additions win over this file.
Read-only until the user approves the findings; then each approved item is its own commit or few.

## Priorities

1. **Accuracy:** files say what's true now; nothing stale reads as current.
2. **Token efficiency:** what every session loads (`AGENTS.md`, `STATUS.md`, a README, the overlays) stays small.
3. **Agent-friendliness:** one place per rule, parseable state, checks that run themselves.
4. **Human-friendliness:** people can scan it raw, in a terminal or an editor.

## Review (read-only)

1. Read `.pm/self-review-log.md`, if it exists: recheck what earlier runs fixed (did it hold?) and what they deferred.
2. Measure: `wc -c` of `AGENTS.md`, `STATUS.md`, `DECISIONS.md`, the overlays and each README; `pm check --facts`; requester or date notes in prose, cited short hashes, past "until" or "by" dates.
3. Spot-check what the checks can't see:
   - worktrees missing on this machine but present on another (create them from the remote branches before calling them stale);
   - `STATUS.md` lines that repeat each other;
   - rules duplicated across `AGENTS.md`, overlays and READMEs, or contradicting the core rules;
   - prose rules that keep being broken (candidates for a check, or a lesson for the plugin).
4. Report the findings numbered and grouped by priority, each with evidence and a fix, then a suggested order.
   **Wait for the go-ahead.**

## Apply (after the go-ahead)

- Work in the suggested order; take the git lock on the project meta first (`pm lock`, core rules, "Git"), commit per item, push once at the end as `meta.push` allows.
- Big README rewrites: delegate to a cheap model, one or two files per delegate, with the `prune` skill's rules, naming which files each may edit.
  Then verify mechanically (every `- [ ]` line kept verbatim, no stale facts added), and check every claim that something "moved" to another file: a delegate can't edit outside its scope.
- Prefer a check over a prose rule: a rule a check enforces stays true.
  A check this project alone needs goes in its overlay as a procedure; a generic one is a lesson for the plugin.
- End with a short report.

## Run log

Append one entry of at most 10 lines to `.pm/self-review-log.md` (create it if missing): the date, outcomes, lessons, deferred items.
Drop earlier entries' detail once nothing refers to it; commit it as `self-review: run log`.
