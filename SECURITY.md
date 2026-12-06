# Security

## Reporting a vulnerability

Please report security problems privately, not in a public issue: open the repository's **Security** tab and choose **Report a vulnerability**. Once a fix is released, the advisory is published with credit to you, unless you'd rather not be named.

Helpful to include: the version (`applecal-mcp --version`), which part is affected (local server, Python remote connector or Cloudflare Worker), and steps to reproduce. Leave real calendar data, passwords and tokens out of the report.

## Supported versions

Only the latest release gets fixes. Update with `uvx applecal-mcp@latest`, or redeploy the Worker from the latest `main`.

## What is in scope

- **Local server** (PyPI package, Claude Code plugin, desktop extension): it should reach nothing but EventKit on your Mac, and change calendars and reminders only through the tools marked as writing. The helper app `Apple Calendar MCP.app` should grant calendar access to this server and nothing else.
- **Remote connector** (Python `serve-http` and the Cloudflare Worker): the sign-in page, OAuth (client registration, redirect URIs, tokens, refresh token rotation), the lockout and rate limits, and how the iCloud app-specific password is stored and used. The [security notes](README.md#security-notes) describe the intended behaviour.
- **Release pipeline**: anything that would let someone other than this repository's workflows publish to PyPI, the MCP Registry or GitHub releases.

Out of scope: event titles, notes and locations that try to instruct Claude (the server's instructions tell Claude to treat them as data, and the write tools are marked so Claude can ask first), and problems in Apple's, Cloudflare's or Anthropic's own services.
