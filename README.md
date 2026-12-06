# applecal-mcp

[![CI](https://github.com/oguz-kagan-gocmez-edu/applecal-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/oguz-kagan-gocmez-edu/applecal-mcp/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Platform](https://img.shields.io/badge/platform-macOS-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

A [Model Context Protocol](https://modelcontextprotocol.io) server that lets Claude **read and manage your Apple Calendar and Reminders**: list your schedule, find free time, and create, move or delete events, including recurring ones. Larger changes can be previewed first and undone afterwards.

It talks to macOS through Apple's **EventKit** framework. That is the same database Calendar.app uses, so every account synced on your Mac (iCloud, Google, Exchange, your university's Outlook) shows up through one interface. Nothing leaves your machine except what Claude reads in the conversation.

In Claude Desktop it installs with one click as an [extension](#claude-desktop-extension-one-click). It can also run as a **remote connector** for claude.ai on the web and on your phone: your own small server that talks to iCloud over CalDAV and signs Claude in with OAuth. See [Remote connector](#remote-connector-claudeai-web-and-mobile).

<!-- mcp-name: io.github.oguz-kagan-gocmez-edu/applecal-mcp -->

```text
You:    Find me two free hours this week for the CS350 project, then block them.
Claude: ▸ get_time_context  ▸ find_free_slots  ▸ create_event
        Booked "CS350 project" Thu 13:00–15:00 in Work. Wednesday 09:00–11:00 was also free.

You:    What does my day look like?
Claude: ▸ agenda
        Lecture until 12:00, then lunch, which overlaps it by 30 minutes. You're free
        12:30–16:00. The 16:00 design review is still waiting for your reply.
```

## Features

| Tool | What it does | Kind |
|---|---|---|
| `get_time_context` | Current local date, time and time zone, so "next Friday" resolves correctly | read |
| `list_calendars` | Calendars with account, colour and whether they're writable | read |
| `list_events` | Events in a range, with recurring events expanded into occurrences | read |
| `search_events` | Case-insensitive search across title, location and notes; all terms must match | read |
| `get_event` | Full details, including attendees and repeat rule | read |
| `agenda` | A day (or up to 14) in one call: what's on now and next, all-day items, busy minutes, free gaps left, overlaps and unanswered invitations | read |
| `find_conflicts` | Double bookings: pairs of events that overlap and both take the time | read |
| `calendar_stats` | Where the time goes in a range: busy time per day and weekday, in and out of working hours, per calendar, and the titles that take the most time | read |
| `find_duplicates` | Events that look like copies of each other (same title, start and end), across calendars; copied repeating series come back as one group | read |
| `export_ics` | A date range as iCalendar (.ics) text, to share or move to another app; repeating events come out as one event per occurrence | read |
| `import_ics` | Add the events from .ics text, skipping ones already in the calendar; the whole import is one undoable change, and anything it can't represent exactly is listed with the reason. `dry_run` previews it first. Outlook and Teams files work too: Windows time-zone names are mapped to real zones, and Teams, Zoom, Meet and Webex join links become the event's URL | write |
| `find_free_slots` | Gaps of at least *N* minutes within working hours, with an optional buffer around other events, skipping weekends if you want | read |
| `create_event` | Timed or all-day events, with alarms, URL and repeat rules | write |
| `update_event` | Partial edits. Recurring events take `span`: `this`, `future` or `all` | write |
| `delete_event` | Delete one occurrence, this and later ones, or the whole series | destructive |
| `apply_changes` | Up to 25 creates, updates and deletes in one go, all-or-nothing: everything is checked first, and a failure part-way rolls back the rest. `dry_run` shows the result without changing anything | destructive |
| `undo_change` | Undo the latest change (or one picked from `list_changes`), including a whole batch | destructive |
| `list_changes` | Recent changes made through the server, and whether each can be undone | read |
| `respond_to_invitation` | Accept, decline or tentatively accept an invitation, for the whole series or one occurrence (iCloud/CalDAV backend only) | write |
| `list_reminder_lists` | Your Apple Reminders lists (macOS only) | read |
| `list_reminders` | Open, completed or all reminders, soonest due first, with `overdue` marked; filter by list, due date or words | read |
| `create_reminder` | Add a reminder with an optional due date or date and time, notes and priority | write |
| `update_reminder` | Change title, notes, due date, priority or list; mark done or not done | write |
| `complete_reminder` | Tick a reminder off (or back on) | write |
| `delete_reminder` | Delete a reminder | destructive |

Other parts of the design:

- **Free/busy that matches reality.** Free time, busy minutes and conflicts ignore all-day events, events marked *free*, canceled events and invitations you declined. Invitations you haven't answered still count as busy, and `agenda` lists them separately.
- **Tool annotations.** Each tool is marked read-only or destructive, so clients can ask you before they change anything.
- **Read-only mode.** `--read-only` (or `APPLE_CALENDAR_READ_ONLY=1`, or the switch in the extension's settings) runs the server without the write tools at all.
- **Preview first.** `apply_changes` and `import_ics` take `dry_run`: the same checks as the real call (including read-only and unknown calendars), and the events as they would look, without writing anything. Claude is told to show the preview before larger changes.
- **Answer invitations.** On the iCloud (CalDAV) backend and the remote connector, `respond_to_invitation` sets your reply and iCloud tells the organizer. It needs the sign-in name to be the email address the invitation was sent to. EventKit gives apps no way to reply, so on the Mac backend the tool is not offered; answer in the Calendar app there. Replies are not in the undo log, because the organizer has already been told.
- **Reminders, on the Mac.** The reminder tools use Apple Reminders through EventKit, with their own macOS permission that is asked for only the first time a reminder tool is used. A due time also sets an alert then, as the Reminders app does. iCloud doesn't serve reminders over CalDAV any more, so the CalDAV backend and the remote connector don't offer these tools. Reminder changes are not in the undo log. `--no-reminders` (or `APPLE_CALENDAR_NO_REMINDERS=1`) leaves the tools out, and the per-calendar access options apply to reminder lists by id or title too.
- **Undo that won't clobber anything.** Every write is logged with the event before and after. Undo restores it exactly, or refuses: if the event was edited again since, or if the change can't be reversed exactly (edits to several occurrences of a repeating event, a deleted occurrence, a deleted invitation whose invites can't be resent). The log keeps the last 50 changes, in memory on your Mac.
- **Per-calendar access.** Mark calendars read-only, or hide them from Claude entirely. See [Choosing which calendars Claude can touch](#choosing-which-calendars-claude-can-touch).
- **Prompt-injection hygiene.** The server tells the model that event text is untrusted data. Anyone who sends you an invite controls that text.
- **Typed output.** Every tool returns JSON with a published output schema, generated from pydantic models.

## How it works

```mermaid
flowchart LR
    C[Claude Desktop / Claude Code] -- "JSON-RPC over stdio" --> S
    subgraph S [applecal-mcp]
        direction TB
        T["server.py<br/>MCP tools + schemas"] --> V["service.py<br/>validation, defaults,<br/>search, free slots"]
        V --> P{{"CalendarStore<br/>(Protocol)"}}
        P --> EK["eventkit_store.py<br/>PyObjC → EventKit"]
        P --> CD["caldav_store.py<br/>CalDAV → iCloud"]
        P --> M["memory_store.py<br/>in-memory (tests, demo)"]
    end
    EK --> DB[(macOS Calendar database<br/>iCloud · Google · Exchange)]
    W[claude.ai web / mobile] -- "HTTPS + OAuth<br/>remote.py" --> S
    CD --> IC[(iCloud CalDAV)]
```

- **`server.py`** declares the tools. The function signatures and pydantic `Field` descriptions become the JSON Schema Claude sees. The file contains no logic.
- **`service.py`** turns loose model input into precise requests. It parses ISO 8601, fills defaults (a 1-hour duration, all-day ranges, search windows), keeps the duration when only the start time moves, and builds search and free-slot finding on top of plain CRUD.
- **`CalendarStore`** is a six-method protocol with three backends. EventKit is the local one. CalDAV powers the remote connector. The in-memory backend reproduces the recurrence semantics both of them follow, so the service and MCP layers are tested on Linux CI.
- **`remote.py`** serves the same tools over streamable HTTP, behind a single-owner OAuth authorization server (dynamic client registration, PKCE, rotating refresh tokens, hashed storage).
- **`scheduling.py`** finds free slots with interval arithmetic: sort, merge the busy intervals, then sweep each day with two pointers. That is O(n log n + d) for n events over d days.

### Design decisions worth knowing

- **Occurrence ids.** EventKit gives every occurrence of a recurring event the same `eventIdentifier`. Ids here are `"<eventIdentifier>|<original start>"`, built from EventKit's `occurrenceDate`. Each id therefore points at exactly one occurrence, even after that occurrence has been moved.
- **`span = all`.** EventKit only has *this* and *future* spans. *All* is implemented as *future* applied to the first occurrence. The target occurrence's time change is converted into the same shift for the whole series.
- **Exclusive ends.** For an all-day event on 3 Nov, `end` is `2026-11-04T00:00`, the same convention as iCalendar `DTEND`. EventKit internally reports `23:59:59` on the last day, so the backend normalises in both directions. On input, an all-day `end` is the *inclusive* last date, because that is how people say it ("5th to 7th").
- **Concurrency.** The MCP SDK runs sync tools on worker threads. All EventKit calls go through one lock, and each call runs inside an Objective-C autorelease pool.

## Requirements

- macOS 13 or later (macOS 14+ uses the newer full-access permission API)
- Claude Desktop, Claude Code, or another MCP client
- For the Claude Desktop extension, nothing else: Claude Desktop brings uv and Python. For the other setups, Python 3.11+ and [uv](https://docs.astral.sh/uv/)

## Claude Desktop extension (one click)

The easiest way to use it in **Claude Desktop**: no terminal, no config file.

1. Download `applecal-mcp-<version>.mcpb` from the [latest release](https://github.com/oguz-kagan-gocmez-edu/applecal-mcp/releases/latest).
2. Double-click it (or drag it onto Claude Desktop's **Settings → Extensions**) and click **Install**.
3. Ask Claude something like *"what's on my calendar this week?"*. macOS asks once for access to **"Apple Calendar MCP"**: choose **Allow Full Access** for Calendar and, if you use them, Reminders.

The extension's settings page has the same options as the command line: read-only mode, read-only, hidden or only-these calendars, and leaving out Reminders. Claude Desktop installs the server from PyPI with uv. On first start the extension writes the helper app to `~/Applications/Apple Calendar MCP.app` (see [macOS permissions](#macos-permissions-read-this-if-nothing-works)), and it updates the helper only when a new version changes it.

## Claude plugin

The quickest way to use it in **Claude Code** (and in **Cowork** sessions that run on your Mac) is the plugin. It adds the server and a short skill that teaches Claude the workflow and the one-time permission setup. Install it in Claude Code:

```text
/plugin install applecal-mcp --marketplace oguz-kagan-gocmez-edu/applecal-mcp
```

On Claude Code older than 2.1.275, add the marketplace first:

```text
/plugin marketplace add oguz-kagan-gocmez-edu/applecal-mcp
/plugin install applecal-mcp@applecal-mcp
```

You need [uv](https://docs.astral.sh/uv/) on your `PATH`. The first start takes a little longer while uv installs the dependencies.

Then do the permission setup once. Ask Claude to *"set up calendar access"* and it runs `install-app` and `doctor` for you, or run them yourself as in [Setup](#setup). The plugin runs from source, so its `install-app` compiles the helper and needs the Xcode Command Line Tools; without them, `uvx applecal-mcp install-app` installs the same helper prebuilt, and the plugin uses it. If you set up the helper app before, the plugin reuses it. See [macOS permissions](#macos-permissions-read-this-if-nothing-works) for what the helper app is.

Things to ask:

- *"What does my week look like, and where do I have conflicts?"*
- *"Find two free hours before Friday for the CS350 project and book them."*
- *"Move all my Friday meetings to Monday. Show me the result before you change anything."*
- *"What's due today in Reminders?"*

Plain chats on claude.ai, the desktop app and phones don't run local servers. For those, use the [remote connector](#remote-connector-claudeai-web-and-mobile).

### What the plugin runs and sends

- **What it starts.** Claude Code runs `uv run --locked --no-dev --project <plugin folder> applecal-mcp`. On the first start uv installs the exact dependency versions from `uv.lock` (`mcp`, `pydantic`, `pyobjc-framework-EventKit` and what they need) from PyPI into a `.venv` inside the plugin folder, and downloads Python 3.11+ if none is installed. After a plugin update this happens once more.
- **What it reads and writes.** The server only talks to macOS EventKit, the database behind Calendar and Reminders on your Mac. It makes no network requests of its own, has no analytics and writes no events, reminders or logs to disk. For undo, it keeps the last 50 calendar changes, with the events before and after, in memory until the server stops. What a tool returns goes into your Claude conversation; that is the only way your events and reminders leave your Mac through the plugin, and your Claude account's privacy settings apply there. Calendars synced to iCloud, Google or Exchange keep syncing through macOS as usual.
- **Changes to your calendars and reminders.** Only through tools marked as writing or destructive, so Claude can ask before running them:
  - events: `create_event`, `update_event`, `delete_event`, `apply_changes` (several at once), `import_ics` and `undo_change`;
  - reminders: `create_reminder`, `update_reminder`, `complete_reminder` and `delete_reminder`.

  Start the server with `--read-only` to remove all of them, with `--no-reminders` to leave Reminders out, or [hide single calendars](#choosing-which-calendars-claude-can-touch).
- **The helper app.** `install-app` runs only when you (or Claude, with your go-ahead) run it. It writes the ad-hoc-signed `~/Applications/Apple Calendar MCP.app` around a ~70-line C launcher: compiled with `clang` from a checkout, or prebuilt in the PyPI package. Delete that app to remove it.
- **No accounts or credentials.** The plugin asks for no passwords or tokens. Your calendar accounts stay configured in macOS.
- **Questions.** Open an [issue](https://github.com/oguz-kagan-gocmez-edu/applecal-mcp/issues); please leave private calendar details out of it.

This section covers the plugin and the local server. The [remote connector](#security-notes) works differently: it runs on your own server or Cloudflare account and signs in to iCloud.

This is an unofficial project and isn't affiliated with Apple.

## Setup

```bash
git clone https://github.com/oguz-kagan-gocmez-edu/applecal-mcp.git
cd applecal-mcp
uv sync
uv run applecal-mcp install-app   # builds the helper app that holds calendar permission
uv run applecal-mcp doctor        # asks for permission, lists your calendars
```

`doctor` triggers a macOS prompt for **"Apple Calendar MCP"**. Choose **Allow Full Access**. You only do this once: Claude Desktop, Claude Code and Terminal all reuse that permission. From a clone, `install-app` compiles the launcher, so it needs the Xcode Command Line Tools (`xcode-select --install`). The PyPI package below doesn't.

### Without cloning (PyPI)

The server is also on PyPI as [`applecal-mcp`](https://pypi.org/project/applecal-mcp/), so `uvx` can run it without a clone. This is the easiest setup: the package carries the helper's launcher prebuilt (for Apple silicon and Intel), so nothing is compiled and Xcode isn't needed:

```bash
uvx applecal-mcp install-app
uvx applecal-mcp doctor
claude mcp add apple-calendar -s user -- uvx applecal-mcp
```

In Claude Desktop, use `"command": "/opt/homebrew/bin/uvx"` and `"args": ["applecal-mcp"]` (run `which uvx` for your path). To install it into an environment of your own instead, run `pip install applecal-mcp`.

Up to 0.4.2 the package was called `apple-calendar-eventkit-mcp`. See [Renamed in 0.5.0](#renamed-in-050).

### Claude Desktop

Open **Settings → Developer → Edit Config** and add the server (template: [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "apple-calendar": {
      "command": "/opt/homebrew/bin/uv",
      "args": ["--directory", "/Users/YOU/Projects/applecal-mcp", "run", "applecal-mcp"]
    }
  }
}
```

Use absolute paths. Run `which uv` to find yours. Quit Claude Desktop completely (⌘Q) and reopen it.

### Claude Code

```bash
claude mcp add apple-calendar -s user -- uv --directory /Users/YOU/Projects/applecal-mcp run applecal-mcp
```

### Options

```
applecal-mcp [--read-only] [--no-reminders] [--timezone Europe/Istanbul] [--log-level INFO]
applecal-mcp --backend memory --demo     # fake data, no Mac needed
applecal-mcp doctor
applecal-mcp install-app [--dest PATH] [--from-source]
applecal-mcp --backend caldav doctor     # iCloud over CalDAV (CALDAV_* env vars)
applecal-mcp serve-http [--host H] [--port P]   # remote connector, see below
```

`--read-only` and `--no-reminders` can also be set with `APPLE_CALENDAR_READ_ONLY=1` and `APPLE_CALENDAR_NO_REMINDERS=1`, which is how the Claude Desktop extension passes its settings.

### Choosing which calendars Claude can touch

Three options, each a comma-separated list of calendar ids or titles (`doctor` prints both):

| Option | Environment variable | Effect |
|---|---|---|
| `--read-only-calendars` | `APPLE_CALENDAR_READ_ONLY_CALENDARS` | Claude can read these but can't create, change, move or delete anything in them |
| `--hidden-calendars` | `APPLE_CALENDAR_HIDDEN_CALENDARS` | Claude can't see these at all: not in `list_calendars`, no events, ids act as if they don't exist, and their time counts as free |
| `--only-calendars` | `APPLE_CALENDAR_ONLY_CALENDARS` | Shows only these; every other calendar is hidden |

Titles are matched case-insensitively and match every calendar with that title, so use the id when two accounts have a calendar with the same name. If a calendar is in both lists, hidden wins. For example, in Claude Desktop's config:

```json
"args": ["--read-only-calendars", "Work", "--hidden-calendars", "Family,Therapy"]
```

`doctor` shows each calendar as `[rw]`, `[ro]` or `[hidden]` with your settings applied, and warns about names that match nothing (usually a typo). The checks run in front of the backend, so every tool goes through them.

## macOS permissions (read this if nothing works)

macOS protects calendars with TCC (Transparency, Consent and Control). It asks on behalf of the **responsible app**: normally the GUI app that started the process. Since macOS 14 that app must declare `NSCalendarsFullAccessUsageDescription` in its Info.plist, or the request is **refused without any prompt**. Terminal and Claude don't declare it, so running the server directly fails with *"macOS refused calendar access without showing a prompt"*.

`install-app` fixes this. It builds `~/Applications/Apple Calendar MCP.app`, a tiny ad-hoc-signed bundle with no Dock icon. The bundle declares calendar access and contains a ~70-line C launcher ([`launcher.c`](src/apple_calendar_mcp/macos_helper/launcher.c)). Releases on PyPI ship that launcher prebuilt, compiled from the same commit by the [release workflow](.github/workflows/release.yml) on GitHub's macOS runners; from a git checkout it's compiled locally. Pass `--from-source` to compile it yourself either way. When the bundle is installed, `applecal-mcp` re-runs itself through the launcher. The launcher makes the bundle responsible for its own permissions, so macOS asks for "Apple Calendar MCP" whichever app started the server. Your Claude config doesn't change.

- Choose **Allow Full Access**. "Add Events Only" is not enough to read your events.
- Reminders have their own permission. macOS asks for it the first time a reminder tool runs (or when `doctor` checks reminders). A helper app installed before reminder support doesn't declare it: run `install-app` again, then `doctor`.
- To change your answer later: **System Settings → Privacy & Security → Calendars** (or **Reminders**) **→ Apple Calendar MCP**.
- The helper app can't read files under Desktop, Documents, Downloads or iCloud Drive, so it isn't used when the server runs from a checkout there; `doctor` says so. Move the checkout (for example to `~/src`) or install from PyPI.
- `doctor` shows whether the helper app is in use. Set `APPLE_CALENDAR_MCP_NO_APP=1` to bypass it.
- Rebuilding the app (for example after an upgrade) may ask for permission once more.
- Without a GUI session (SSH, launchd), the prompt can never appear. The server times out after 30 s with a clear error instead of hanging.

## Remote connector (claude.ai web and mobile)

The local server only works where it runs: your Mac. To use your calendar from claude.ai in a browser or the Claude phone app, run your own copy of the **remote connector**. It talks to iCloud over CalDAV and is added to Claude as a custom connector. The easiest home for it is Cloudflare's free Workers plan: no server, no card, always on.

```mermaid
flowchart LR
    A[Claude on web / phone] -- "HTTPS + OAuth" --> B[your connector<br/>Cloudflare Worker or your own server]
    B -- "CalDAV + app-specific password" --> C[(iCloud Calendar)]
```

Each person runs their own copy with their own credentials. Nobody else holds your Apple ID details.

### 1. Create an app-specific password
At [appleid.apple.com](https://appleid.apple.com) go to **Sign-In and Security → App-Specific Passwords** and create one called "Claude calendar". You can revoke it there at any time.

### 2. Deploy it

#### Free, on Cloudflare Workers (recommended)
The `worker/` folder is the same connector written for [Cloudflare Workers](https://developers.cloudflare.com/workers/): same tools, same sign-in page. The free plan is plenty for one person (100,000 requests a day) and needs no card. You don't need a Mac for this, only [Node.js](https://nodejs.org) 22 or newer and [git](https://git-scm.com).

1. Get the code:
   ```bash
   git clone https://github.com/oguz-kagan-gocmez-edu/applecal-mcp.git
   cd applecal-mcp/worker && npm ci
   ```
2. Create a free account at [dash.cloudflare.com](https://dash.cloudflare.com/sign-up). Then sign in from the terminal, giving Wrangler only the four permissions this needs (plain `wrangler login` asks for access to your whole account):
   ```bash
   npx wrangler login --use-keyring --scopes account:read user:read workers_scripts:write workers_kv:write
   ```
   `--use-keyring` keeps the token in your OS keychain instead of a plain file.
3. Set your time zone: `TZ` in `worker/wrangler.jsonc` (an IANA name such as `Europe/Istanbul` or `America/New_York`).
4. Deploy:
   ```bash
   npx wrangler deploy
   ```
   The first deploy creates the storage for sign-ins (`OAUTH_KV`) and, if your account has none yet, a `workers.dev` subdomain. It prints your address, `https://apple-calendar-mcp.<your-subdomain>.workers.dev`. Your connector URL is that address plus `/mcp`.
5. Add the secrets. Each command asks for the value; it is stored encrypted at Cloudflare, can't be read back, and takes effect at once:
   ```bash
   npx wrangler secret put CALDAV_USERNAME     # your Apple ID email
   npx wrangler secret put CALDAV_PASSWORD     # the app-specific password from step 1 above
   npx wrangler secret put CONNECTOR_PASSWORD  # a new random password, 12+ characters; you'll type it once when connecting
   ```
   To make the connector password without it ever showing on screen (macOS; it lands in your clipboard for your password manager):
   ```bash
   openssl rand -hex 24 | tr -d '\n' | tee >(pbcopy) | npx wrangler secret put CONNECTOR_PASSWORD
   ```
6. Check it: `https://<your address>/healthz` should show `{"ok":true}`. Then sign out of Wrangler:
   ```bash
   npx wrangler logout
   ```

**Updating.** Only changes to the code (`worker/src`) or to `wrangler.jsonc` need a deploy: `git pull`, log in as in step 2, `npx wrangler deploy`, log out. Changing a secret needs only `npx wrangler secret put …`.

**Troubleshooting.** `npx wrangler tail` shows the live log (passwords and tokens are never logged).
- *"This connector isn't set up yet"* (HTTP 503): the log says which setting is missing or invalid. A `CONNECTOR_PASSWORD` that is short or still the example from `.env.example` is refused on purpose.
- *"The CalDAV server rejected the login"*: `CALDAV_USERNAME` or `CALDAV_PASSWORD` is wrong. Apple shows an app-specific password only once, and revokes all of them when you change your Apple ID password. Create a new one and run `npx wrangler secret put CALDAV_PASSWORD` again. No redeploy or reconnect is needed.
- *No "App-Specific Passwords" on the Apple page*: turn on two-factor authentication for your Apple ID first. School or work (managed) Apple IDs can't create them.
- *Claude asks permission before each change*: that's claude.ai confirming tools that change your calendar. You can set the read-only tools to "Always allow" under Settings → Connectors.

#### Or run the Python server yourself
Configure it:
```bash
cp .env.example .env
```
Fill in `CALDAV_USERNAME` (your Apple ID), `CALDAV_PASSWORD` (the app-specific password), `PUBLIC_URL` (the https address of your server), `CONNECTOR_PASSWORD` (a long random string you'll type once when connecting) and `TZ`.

Check the iCloud side before deploying:
```bash
uv sync --extra remote
uv run --env-file .env applecal-mcp --backend caldav doctor
```

Then run it with Docker, on any host:
```bash
docker compose up -d
```
Or without Docker: `uv run --env-file .env applecal-mcp serve-http`.

claude.ai only connects to **https** addresses. Use your host's HTTPS (Fly.io, Render, Railway and similar give you one), a reverse proxy like Caddy, or, to try it from your own computer, a tunnel:
```bash
cloudflared tunnel --url http://localhost:8000
```
Put the `https://….trycloudflare.com` address it prints into `PUBLIC_URL` and restart the server. (Quick tunnels get a new address each time; use a named tunnel or a host for something permanent.)

**On a server with Caddy (Google Cloud VM).**
`docker-compose.https.yml` adds [Caddy](https://caddyserver.com), which gets the HTTPS certificate by itself. Any small Linux server with a public IP works; Google Cloud's always-free `e2-micro` (us-west1, us-central1 or us-east1) is enough:
```bash
gcloud compute instances create calendar-mcp --zone=us-central1-a --machine-type=e2-micro \
  --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=30GB \
  --boot-disk-type=pd-standard --tags=https-server
gcloud compute firewall-rules create allow-web --allow=tcp:80,tcp:443,udp:443 --target-tags=https-server
gcloud compute scp deploy/gcp/setup-vm.sh calendar-mcp:~ --zone=us-central1-a
gcloud compute ssh calendar-mcp --zone=us-central1-a --command='bash setup-vm.sh'
```
The script installs Docker, clones the repo and tells you what to put in `.env`. No domain needed: `<ip-with-dashes>.sslip.io` points at your IP. Then, on the server:
```bash
docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
```
Set a billing budget alert: Google's free tier rules can change, and the public IP may be billed.

### 3. Add it to Claude
In claude.ai: **Settings → Connectors → Add custom connector**. Enter your connector URL (`https://…workers.dev/mcp`, or `https://<your server>/mcp`), click **Connect**, and type your `CONNECTOR_PASSWORD` on the page that opens. The connector now appears in your connectors list on web, desktop and mobile.

### Security notes
- Claude gets in only through OAuth. Registration accepts only Claude's own redirect URIs. `http://localhost` (for the MCP Inspector) is allowed only when `PUBLIC_URL` is itself localhost, or with `OAUTH_ALLOW_LOCALHOST=1`.
- The login page names the site the sign-in will return to, compares the password in constant time, and locks out after repeated failures (5 per IP, 20 overall, per 15 minutes). The server refuses to start with the example password from `.env.example`.
- Access tokens last 1 hour, refresh tokens 30 days and rotate on every use. If an old refresh token is ever replayed, the whole grant is revoked and you sign in again. Codes and tokens are stored only as SHA-256 hashes in `DATA_DIR/auth.db` (owner-only permissions).
- On Cloudflare Workers, `/register` and `/authorize` are rate limited per client IP (10 a minute), so scripted abuse can't burn through the free plan's daily KV write quota and block sign-ins.
- Public endpoints are bounded: a flood of client registrations can't push out a signed-in Claude, and unfinished sign-ins are capped.
- Host and Origin headers are checked against `PUBLIC_URL`. Logs never contain credentials, tokens or event contents.
- The Docker setup runs as a non-root user with a read-only filesystem, no Linux capabilities, and the port bound to `127.0.0.1` so only your HTTPS proxy reaches it.
- `--read-only` works here too, if you want Claude on the web to only read your calendar (on Workers: `"READ_ONLY": "1"` in `wrangler.jsonc`).
- Undo works here too. On Cloudflare Workers the change log is kept in Workers KV (each request starts fresh), so the before and after copies of changed events stay there for 24 hours, then expire.
- Per-calendar access works here too: set the `APPLE_CALENDAR_*_CALENDARS` variables (see [Choosing which calendars Claude can touch](#choosing-which-calendars-claude-can-touch)). On Workers they are `READ_ONLY_CALENDARS`, `HIDDEN_CALENDARS` and `ONLY_CALENDARS` in `wrangler.jsonc`.
- On Cloudflare Workers, OAuth is handled by Cloudflare's [`workers-oauth-provider`](https://github.com/cloudflare/workers-oauth-provider): tokens are stored hashed in Workers KV and props are encrypted with the token. The same rules apply (Claude-only redirect URIs, 1 hour access tokens, 30 day rotating refresh tokens, lockout), with two differences: an old refresh token keeps working until its replacement is first used, and the lockout counter lives in KV, which is eventually consistent, so the limit is approximate.

### What the remote connector can't see
It reads **iCloud** calendars only. Google, Exchange or university calendars that your Mac syncs through Calendar.app are not on iCloud, so only the local (EventKit) server sees them. Subscribed calendars and Birthdays are not available over CalDAV either.

## Try it without a Mac

The in-memory backend serves a realistic fake week, which is handy with the [MCP Inspector](https://github.com/modelcontextprotocol/inspector):

```bash
npx @modelcontextprotocol/inspector uv run applecal-mcp --backend memory --demo
```

## Development

```bash
uv sync --group dev --extra remote
uv run pytest --cov=apple_calendar_mcp   # about 400 tests (CalDAV ones run against a local Radicale server)
uv run ruff check . && uv run ruff format --check .
uv run mypy src                          # strict
```

The test suite has six layers:

| Layer | File | What it covers |
|---|---|---|
| Unit | `test_timeutil_recurrence.py`, `test_scheduling.py` | ISO parsing, DST-safe recurrence expansion, interval merging and free slots |
| Service | `test_service.py` | Create, update and delete validation, `this` / `future` / `all` semantics on recurring series, agenda, conflicts and buffered free time; `test_access.py` covers per-calendar read-only and hidden calendars through every tool; `test_changes.py` covers undo and batches, and also runs against CalDAV |
| Protocol | `test_server.py` | Full lifecycle over a real MCP client session, schemas, annotations, error mapping |
| Backend | `test_eventkit_mapping.py`, `test_caldav_store.py` | EventKit on a fake PyObjC layer. CalDAV against a real Radicale server, re-running every service scenario plus iCalendar mapping (overrides, EXDATE, all-day, alarms, RRULE) |
| Remote | `test_remote_auth.py` | The whole OAuth flow (registration, login, PKCE, refresh rotation, revocation, expiry, lockout) and tool calls over streamable HTTP |
| CLI | `test_cli.py`, `test_macos_app.py`, `test_mcpb.py` | Backend selection, `--read-only` and `--demo`, `doctor` output, building, updating and relaunching through the helper app, and the extension manifest staying in step with the server |

The Cloudflare Worker has its own TypeScript suite (`cd worker && npm test`): the same service scenarios against Radicale, recurrence and DST checks, a CPU budget check (the free plan allows 10 ms of CPU per request), and the OAuth flow and MCP tools inside `workerd`, the real Workers runtime.

CI runs on Ubuntu (Python 3.11–3.13) and macOS. The macOS job also imports the real PyObjC bindings and builds and signs the helper app. A Docker job builds the remote-connector image and checks it starts and requires a token. A Worker job type-checks, lints, tests and builds the Cloudflare Worker.

### Building the extension

`scripts/build-mcpb.sh` packs [`mcpb/`](mcpb/) into `dist/applecal-mcp-<version>.mcpb`. The bundle holds only the manifest, a five-line entry point and the icon; it pins the server's PyPI version, so build it after that version is published. The release workflow does this and attaches the file to the GitHub release.

### Manual check on a Mac

CI cannot click "Allow" in a permission dialog. Before a release, run through this list:

1. `uv run applecal-mcp doctor` shows all your accounts' calendars.
2. In Claude: "What's on my calendar this week?" The results match Calendar.app.
3. Create a test event. It appears in Calendar.app within a few seconds and syncs to your phone.
4. Create a weekly test event. Move one occurrence (`this`), then rename the rest (`future`), and check Calendar.app.
5. Delete the series (`all`).
6. `doctor` asks for Reminders access and lists your reminder lists. Ask Claude to add a reminder for tomorrow at 9:00: it appears in Reminders.app with an alert, then complete and delete it.
7. After the release, install the `.mcpb` from the GitHub release in Claude Desktop, turn on **Read only** in its settings, and ask for this week's events: they appear, and no write tools are offered.

## Renamed in 0.5.0

Up to 0.4.2 the project went by two names: `apple-calendar-mcp` (the repository, the command and the plugin) and `apple-calendar-eventkit-mcp` (the PyPI package). From 0.5.0 on it is `applecal-mcp` everywhere:

- **PyPI.** `apple-calendar-eventkit-mcp` has been removed from PyPI. Replace it with `applecal-mcp` in your config: `uvx applecal-mcp` instead of `uvx apple-calendar-eventkit-mcp`, and `pip install applecal-mcp`.
- **Command.** `apple-calendar-mcp` still works as a second name for `applecal-mcp`.
- **Repository.** The old GitHub address redirects to the new one.
- **Claude Code plugin.** The plugin's name changed with it, so reinstall it once: `/plugin uninstall apple-calendar-mcp`, then install `applecal-mcp` as in [Claude plugin](#claude-plugin).
- **Claude Desktop extension.** Install the new `.mcpb` file and remove the old *Apple Calendar* extension.
- **Unchanged:** the helper app `Apple Calendar MCP.app` (renaming it would make macOS ask for calendar access again) and the Cloudflare Worker's address (renaming it would change your connector URL).

A config that still runs `apple-calendar-eventkit-mcp` no longer starts; switch it to `applecal-mcp`. Configs that use the `apple-calendar-mcp` command can wait.

## Limitations and roadmap

- **No sending invitations.** Attendees can't be added or removed. Answering an invitation you received works on the iCloud (CalDAV) backend only.
- **Recurrence subset.** Repeat rules support daily, weekly (with weekdays), monthly and yearly frequency, with an interval and a count or until date. More complex rules created in Calendar.app (for example "last Friday of the month") are reported in simplified form.
- **Reminders are macOS only.** Repeating reminders are shown but their rules can't be edited, and subtasks, tags, locations and early alerts aren't covered.
- **Remote connector is self-hosted.** Each person runs their own copy (a free Cloudflare Worker or a server). A shared, multi-user service listed in Claude's connector directory would need encrypted per-user credential storage and Anthropic's review.

## Changes and security

What changed in each release is in [CHANGELOG.md](CHANGELOG.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## License

MIT © Oğuz Kağan Göçmez
