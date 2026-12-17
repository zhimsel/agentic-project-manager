# agentic-project-manager

Rules for anyone, human or agent, working on this repo.
Design: [docs/design.md](docs/design.md).

## Principles

- **Keep it simple until complexity is needed or warranted.**
  Only add new features if a real project actually needs it (or reasonably would in the near future).
- The CLI favors compatibility first, maintainability second, capability third: Python 3.9+ standard library and `git` only, avoid third-party packages and tools whenever possible.
- Skills, rules and templates use tool-neutral wording; tool-specific names live only in the adapter files.

## Markdown

- `markdownlint` enforces the style ([`.markdownlint-cli2.yaml`](.markdownlint-cli2.yaml) says why each setting differs from the defaults), for example aligned tables: they're read raw in editors and diffs, not just rendered.

## Testing

- Run `just setup` once to install the git hooks (`pre-commit`: whitespace, YAML/JSON, `markdownlint`, the tests); `just lint` runs them all.
- Run the tests with `just test`; CI runs them on Linux and macOS, on Python 3.9 and the newest.
- Checks are tested against copies of the fixture projects in `tests/fixtures/`: `good/` passes every check, and each test breaks one thing.

## Releases

- Releases are changelog-based: see "Releases" in [CONTRIBUTING.md](CONTRIBUTING.md).
- Every PR needs a `type:*` label or `skip-changelog`; a user-facing PR (skills, rules, templates, the CLI) needs a changelog entry at release time. Complex PRs with non-obvious release notes can include notes in an `Unreleased` changelog entry (except for PR links).
- A release PR bumps `version` in `.claude-plugin/plugin.json` together with the new `CHANGELOG.md` entry; the tests fail if they differ.
