# agentic-project-manager

Rules for anyone, human or agent, working on this repo.
Design: [docs/design.md](docs/design.md).

## Principles

- **Keep it simple until complexity is needed or warranted.**
  Only add new features if a real project actually needs it (or reasonably would in the near future).
- The CLI favors compatibility first, maintainability second, capability third: Python 3.9+ standard library and `git` only, avoid third-party packages and tools whenever possible.
- Skills, rules and templates use tool-neutral wording; tool-specific names live only in the adapter files.

## Requirements

- [docs/spec.md](docs/spec.md) lists the requirements every change must meet, as `REQ-<AREA>-<NNN>` lines in EARS form; its "Conventions" section says how to add, change or withdraw one.
- A change that alters the design changes the spec in the same PR; a change that breaks a requirement without changing it is a bug.
- A test names the requirements it verifies in a comment above it (`# REQ-LOCK-001`); `tests/test_spec.py` checks both directions.

## Markdown

- Steps and enumerations get one item per line, as a Markdown list, never packed into one line (`(1) ...; (2) ...`): an edit to one item then diffs as one line.
- `markdownlint` enforces the style ([`.markdownlint-cli2.yaml`](.markdownlint-cli2.yaml) says why each setting differs from the defaults), for example aligned tables: they're read raw in editors and diffs, not just rendered.

## Testing

- Run `just setup` once to install the git hooks (`pre-commit`: whitespace, YAML/JSON, `markdownlint`, the tests); `just lint` runs them all.
- Run the tests with `just test`; CI runs them on macOS with Python 3.9 and on Linux with the newest.
- Checks are tested against copies of the fixture projects in `tests/fixtures/`: `good/` passes every check, and each test breaks one thing.

## Releases

- Releases are changelog-based: see "Releases" in [CONTRIBUTING.md](CONTRIBUTING.md).
- Release notes are what `/pm:upgrade` upgrades projects from: write and review them with the repo's `release-notes` skill (`.claude/skills/release-notes/`).
- Every PR needs a `type:*` label or `skip-changelog`; a user-facing PR (skills, rules, templates, the CLI) needs a changelog entry at release time. Complex PRs with non-obvious release notes can carry their own notes, as "Notes in a PR" in [CONTRIBUTING.md](CONTRIBUTING.md) says: no links to the PR itself.
- A release PR bumps `version` in `.claude-plugin/plugin.json` together with the new `CHANGELOG.md` entry; the tests fail if they differ.
