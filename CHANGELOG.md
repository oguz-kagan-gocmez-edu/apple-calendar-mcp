# Changelog

Notable changes in each release. Versions follow [semantic versioning](https://semver.org/); while the version starts with 0, a minor release can change behaviour. Numbers like #23 are pull requests.

## 0.5.2

- PyPI page: links to the repository, documentation, issues and releases, plus Python version classifiers and more keywords.
- The PyPI page no longer says that `apple-calendar-eventkit-mcp` points to this package.

## 0.5.1 — 2026-12-06

- The release workflow publishes the old PyPI name in a separate job, so a failure there no longer holds back the MCP Registry or the desktop extension (#28).
- The old name, `apple-calendar-eventkit-mcp`, has since been deleted from PyPI (#29). Use `applecal-mcp`.

## 0.5.0 — 2026-12-06

- **Renamed to `applecal-mcp`** everywhere: the PyPI package, the command, the Claude Code plugin, the desktop extension, the MCP Registry entry and the repository (#26, #27). `apple-calendar-mcp` still works as a second command name. The plugin needs to be reinstalled once; see [Renamed in 0.5.0](README.md#renamed-in-050).
- Unchanged: the helper app `Apple Calendar MCP.app` and its calendar permission, and the Cloudflare Worker's address.

## 0.4.2 — 2026-12-03

- Every tool has a title, as the Claude plugin directory asks (#25).
- README: the "What the plugin runs and sends" section covers reminders, batch changes, ICS import and the in-memory undo log; example requests added.

## 0.4.1 — 2026-11-13

- `import_ics` reads Outlook and Teams files: Windows time-zone names map to real zones, zones defined inside the file are used, and Teams, Zoom, Meet and Webex links become the event's URL (#23).

## 0.4.0 — 2026-11-13

- `dry_run` on `apply_changes` and `import_ics`: preview the result without changing anything (#20).
- One-click Claude Desktop extension (`.mcpb`), attached to each GitHub release (#21).

## 0.3.0 — 2026-11-13

- `agenda` and `find_conflicts`; `find_free_slots` takes buffers and leaves room for unanswered invitations (#9).
- Per-calendar access: read-only, hidden, or only some calendars (#10).
- `apply_changes` for all-or-nothing batches, and `undo_change` / `list_changes` (#11).
- The PyPI package ships the helper app's launcher prebuilt, so `install-app` needs no Xcode (#12).
- `respond_to_invitation` on the CalDAV backend and the remote connector (#14).
- `find_duplicates`, `export_ics` / `import_ics`, `calendar_stats`, and Apple Reminders on the Mac (#19).

## 0.2.0 — 2026-11-12

- Remote connector for claude.ai on the web and phones: iCloud over CalDAV with OAuth, as a Python server (#2) or for free on Cloudflare Workers (#3), with rate limiting and lockout (#4).
- Claude Code plugin with a setup skill (#6, #7).
- Published to PyPI and the MCP Registry on version tags (#8).

## 0.1.0 — 2026-10-31

- First release: a local MCP server for Apple Calendar on macOS through EventKit, with a helper app that holds the calendar permission (#1).
