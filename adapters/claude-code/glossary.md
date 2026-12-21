# pm glossary: Claude Code

The pm skills and rules use generic terms; in Claude Code they mean:

| Generic term                    | In Claude Code                                                                                                          |
| ------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| ask the user (with options)     | the `AskUserQuestion` tool                                                                                              |
| delegate (to a cheap model)     | a subagent (the `Agent` tool), on Sonnet or Haiku for mechanical collection and distillation                            |
| delegate (for design or review) | a subagent on the session's own model                                                                                   |
| compact the session             | the user runs `/compact` (a session can't run it itself)                                                                |
| clear the session               | the user runs `/clear`, then `/pm:workstream <name>` or `/pm:coordinator`                                               |
| the session's start state       | the git status Claude Code gives the session at its start (its first "Recent commits" line)                             |
| the plugin root                 | `${CLAUDE_PLUGIN_ROOT}`                                                                                                 |
| memory                          | auto-memory (`~/.claude/projects/<cwd, slashes as dashes>/memory/`): an inbox only; promote it to files, then delete it |
| switch the session's directory  | the `EnterWorktree` tool (`ExitWorktree` to switch back); denied unless `worktrees.switch` is on                        |
| the tool's project config       | `.claude/` in the project: `skills/`, `commands/`, hooks in `settings.json`                                             |
| the tool's plugin settings      | `enabledPlugins`, `extraKnownMarketplaces` in `.claude/settings.json`; `--plugin-dir` for one session                   |
| the tool's instructions file    | `CLAUDE.md` (current Claude Code also loads `AGENTS.md`)                                                                |
| a non-interactive test session  | `claude -p --model haiku --effort low`, with `Skill` in `--allowedTools`: without it, no skills are listed or loaded    |
