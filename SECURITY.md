# Security policy

## Reporting a vulnerability

Report vulnerabilities privately through GitHub: on the repo's **Security** tab, choose **Report a vulnerability**.
Please don't open a public issue or discussion for one.

Useful details: the plugin version (`version` in `.claude-plugin/plugin.json`), the agent tool and its version, and steps to reproduce.

This is a one-maintainer project: expect a first reply within a week or so.

## Supported versions

Only the latest release gets fixes.

## Scope

The plugin runs with your agent's permissions: its hooks and the `pm` CLI read and write the project's meta files and run `git` in the repos it names.
In scope: anything that makes the plugin act outside that, such as writing outside the project's checkouts, running commands that project files inject, or leaking file contents into places they shouldn't go.
Out of scope: what an agent does on its own initiative while following the plugin's skills; report those as ordinary issues if a skill invites them.
