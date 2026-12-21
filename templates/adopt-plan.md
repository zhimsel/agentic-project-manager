# Adopting pm

The adopt skill's plan for converting this project to pm; a later adopt session resumes from it instead of surveying again.
The last step deletes it (git keeps it).

**Surveyed at:** <the commit the survey saw, plus "and uncommitted changes" if any>
**Approved:** <no, or who approved the mapping and steps, and when>
**Working directory:** <`.pm/adopt/` (the default), or the directory the user chose instead>
**Rollback:** <the local tag on the old state, or that the user backed up the directory or accepted the risk; backups of untracked files are in the working directory>

## Answers

- Name: <project name>
- Owner: <handle>, <display name>
- Meta mode: <separate or branch>
- Repos: <name: what it holds, remote, default branch, push policy, clone path on this machine; one per line>
- External docs: <none, or where they live and how they're edited>

## Mapping

| Now     | Becomes | Action                                 |
| ------- | ------- | -------------------------------------- |
| <path>  | <path>  | <keep, move, convert, overlay or drop> |

## Dropped

<What the conversion loses (checks pm lacks, rules the core rules cover, skill changelogs), and why that's fine or where it goes instead.>

## Conflicts

Old rules that contradict the core rules or the adopt skill; the user decides each at the go-ahead.

| Old rule | pm says | Recommendation                         | Decision |
| -------- | ------- | -------------------------------------- | -------- |
| <text>   | <text>  | <keep the project's, take pm's, merge> | <user's> |

## For a prune

<Notes found to contradict a decision during the conversion, left as they are for a `/pm:prune` pass afterwards; one per line, with the file and the decision.>

## Steps

- [ ] <one commit each, in order; ticked as each lands>

## Survey

<the output of `pm adopt --survey`, plus what reading the files found>
