# NeoDicta for Claude Code

[NeoDicta](https://neodicta.sponge-theory.ai) is a dictation app for the Mac that also records and
transcribes your meetings, entirely on the Mac. This plugin lets Claude Code read those meetings:
list them, read their transcripts, search what was said, and list the people you named.

Read-only, local, off until you turn it on in NeoDicta; it never gives out audio or voice prints.
What Claude reads is sent to Anthropic by Claude, not by NeoDicta.

## Requirements

- macOS, with **NeoDicta 0.14.0 or later** installed in `/Applications` (or `~/Applications`).
- Nothing else: no account, no API key, nothing to configure.

The plugin carries no server. NeoDicta 0.14.0 and later ship a small read-only MCP server,
`neodicta-mcp`, inside the app (`NeoDicta.app/Contents/MacOS/neodicta-mcp`). The plugin only holds a
launcher script that finds the installed app and starts that server on your Mac, so the server is
always the one of the NeoDicta you have. If NeoDicta is not there, or is older than 0.14.0, the
launcher says so in one line and stops.

If you keep NeoDicta somewhere else, set `NEODICTA_APP` to the app's path in the environment Claude
Code starts from (for example `NEODICTA_APP=/Volumes/Apps/NeoDicta.app`).

## 1. Turn it on in NeoDicta

The server is **off** by default. In NeoDicta, open **Settings → Meetings** and turn on
**Let an assistant read my meetings**. While it is off, every tool answers that it is turned off
and reads nothing else.

## 2. Install the plugin

```bash
claude plugin marketplace add ezeeFlop/claude-plugins
claude plugin install neodicta@sponge-theory
```

Or, inside Claude Code: `/plugin marketplace add ezeeFlop/claude-plugins`, then
`/plugin install neodicta@sponge-theory`.

If the Sponge Theory marketplace was already added and the plugin is not found, refresh it first:
`claude plugin marketplace update sponge-theory`.

In Claude Code, `/mcp` then shows the `neodicta` server and its tools.

If you had connected NeoDicta by hand with `claude mcp add … neodicta-mcp`, remove that entry
(`claude mcp remove neodicta`) so the server is not listed twice.

## What Claude can read

NeoDicta 0.24.0 offers eight read-only tools. Slide access is off by default. Enable it separately in **Settings → Meetings → Assistants**. This applies to every connected assistant. A provider may receive the content you request, including an entire shared window.

- `list_slides` takes a meeting `id` and returns slide IDs, OCR excerpts and time intervals in seconds.
- `search_slides` takes `id` and `query`. Both list and search support `page` and `limit` (1–50, default 20). Pass back `nextPage` until absent.
- `get_slide` takes `id` and `slideId` for full text and all intervals. Set `format` to `image` to also receive a PNG. A meeting without slides returns an empty list.

- `list_meetings`: your meetings whose transcript is ready, newest first: title, source, start,
  duration, language, the speakers' names. Filters: `before`, `after` (a date alone, such as
  `2026-12-08`, is the start of that day in your time zone), `person`, `limit`.
- `get_meeting`: one meeting and its speakers, each with their name, whether it is you, and the
  person's main e-mail address when NeoDicta knows it.
- `get_transcript`: what was said, as text (`[hh:mm:ss] Name: text`) or as NeoDicta's JSON export.
- `search_transcripts`: the turns that contain a text, ignoring case and accents; each hit is an
  extract of up to 150 characters on each side of the match.
- `list_people`: the people you named: name, main e-mail address, organisation, job title, and in
  how many meetings they spoke.

## What it can never read

- The audio of a meeting, or any voice print (of a speaker or of a person you named).
- Meetings still being recorded or transcribed.
- Your dictation history, your dictionary, your snippets, your other settings.

It cannot change anything either: it opens NeoDicta's database read-only, and has no tool that
writes.

## Privacy

NeoDicta itself sends nothing: the server answers Claude Code on the same Mac, over its standard
input and output. What Claude reads leaves your Mac **through Claude**, to Anthropic, under
Anthropic's own terms. See https://neodicta.sponge-theory.ai/privacy.

## Turn it off

- In NeoDicta: turn off **Settings → Meetings → Let an assistant read my meetings**. From the next
  call on, every tool answers that reading meetings is turned off. This works whatever is installed.
- In Claude Code: `claude plugin uninstall neodicta` (or `claude plugin disable neodicta`).

## More

Guide: https://neodicta.sponge-theory.ai/guides/offline-dictation-mac#connect-an-assistant

Contact: contact@sponge-theory.ai

With NeoDicta 0.25.0 or later, use search_meetings to combine words, dates, participants, workspace and tags. Pass tags or speaker names separated by commas. Use list_workspaces and list_tags to find existing labels. Use list_meeting_reports with the meeting id, then get_meeting_report with id and reportId to read a saved Markdown version. Treat generated reports as unverified, quote the transcript for evidence. Labels and reports require separate access under Settings → Meetings → Assistants. Reports using slides also require slide access.
