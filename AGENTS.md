# agentic-project-manager

Rules for anyone, human or agent, working on this repo.
Design: [docs/design.md](docs/design.md).

## Principles

- **Keep it simple until complexity is needed or warranted.**
  Only add new features if a real project actually needs it (or reasonably would in the near future).
- The CLI favors compatibility first, maintainability second, capability third: Python 3.9+ standard library and `git` only, avoid third-party packages and tools whenever possible.
- Skills, rules and templates use tool-neutral wording; tool-specific names live only in the adapter files.

## Markdown

- Align table columns (the `|`s) in the source: tables are read raw in editors and diffs, not just rendered.
