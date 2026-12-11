# Spongram for Codex

Use the same Spongram instance and brain as Claude Code. Both clients share
project/global memory; provenance is recorded with `client=codex` or
`client=claude-code`. Claude Code's integration continues to work independently.

## Install and configure on macOS

Requires Python 3.10+, macOS Keychain and a recent local Codex executable supporting
`http_headers_helper` and the config API (tested with CLI 0.154.0 and the app's
0.153.4 runtime). No additional Python package is required for setup or recall.

```sh
codex plugin marketplace add ezeeFlop/claude-plugins
codex plugin add spongram-codex@sponge-theory-codex
```

Start a new session, then ask **“Configure Spongram”** or invoke the
**spongram-setup** skill. Codex launches the bundled `scripts/configure.py --gui`:

1. A local macOS dialog asks for the instance URL. A saved Codex profile or an
   unambiguous installed Claude Spongram profile supplies the default.
2. Setup first checks for an existing Keychain credential for that URL. If found,
   choose **Réutiliser** or **Autre clé**. Otherwise enter the brain key in a masked
   local dialog, without the `Bearer ` prefix.
3. Setup verifies MCP `initialize` and `tools/list` without accessing memories,
   saves the non-secret settings and registers the HTTP MCP server in Codex.
4. Start a new Codex session and inspect `/mcp` for `spongram`.

These are macOS dialogs launched from Codex, not a form embedded in Codex. There
is no browser, secret pasted into chat, shell export, or manual config-file edit.
The client may require approval to run the setup; macOS may ask for Keychain access.
Installation does not silently execute setup. Cancel exits without saving new settings.

For a user-operated terminal, run `python3 <plugin-root>/scripts/configure.py --terminal`.
An agent-run shell is not an interactive user terminal; use `--gui` from Codex.
Linux and Windows secure setup are not implemented in this release.

## Reuse the Claude Code key

Setup reads only the selected Spongram credential from Claude's Keychain JSON
entry. It identifies the instance through Spongram's non-secret user settings or
the installed user-scope plugin manifest default. The normal Claude configuration
root and explicit `CLAUDE_CONFIG_DIR` / `CLAUDE_SECURESTORAGE_CONFIG_DIR` are supported.
If no matching profile/key is accessible, the masked input remains available.
Ambiguous profiles with different keys are not guessed.

When you select **Réutiliser**, setup imports only the selected plugin key into
`ai.sponge-theory.spongram.codex.v2`. It never updates or deletes Claude's key,
settings or plugin. Claude stores several secrets in a single item: only explicit
setup reads that item, extracts the selected brain key in process, and never
returns/logs the other fields. Runtime does not access that item at all.

The independent Codex copy does not follow later Claude key rotations. Use
interactive setup to change the key in Codex when rotating credentials.

## Fix repeated Keychain prompts / upgrade from 0.5.1 or earlier

After upgrading the plugin, run:

```sh
python3 <plugin-root>/scripts/configure.py --migrate
```

This verifies the existing connection, imports its key into the new Codex-owned
entry and refreshes the durable MCP header helper. macOS may ask once to read the
legacy item. The key is never printed, written in plaintext or passed in argv.
Claude's item and old Codex entries are retained unchanged.

All normal reads use the same bundled native executable installed at
`~/.sponge-theory/codex-keychain/v1/spt-codex-keychain`. It has a local ad-hoc code
signature (not a Developer ID signature), identical bytes across the three Codex
plugins, and a stable path outside Python environments and plugin caches. Plugin
updates reuse that identity. The helper only accepts the three Codex v2 services.
Runtime disables Keychain interaction: a locked or inaccessible item fails with a
setup diagnostic rather than opening repeated dialogs. Unlock the login keychain
and rerun `--migrate` to repair access. Do not grant all applications access.

## Durable configuration and updates

The plugin packages skills and setup scripts. It deliberately has no bundled fixed
MCP URL. Setup registers the **user-level** HTTP MCP server `spongram` through the
Codex config API; this supports a custom URL without modifying the plugin cache.
The API preserves other settings and detects concurrent config changes. An existing
server named `spongram` that was not created by this setup is left untouched.

- `~/.spongram/codex/connection.json`: URL and non-secret credential reference.
- `~/.spongram/codex/runtime/`: private copies of the Keychain reader scripts.
- Codex `config.toml`: URL, `X-Spongram-Client: codex`, and a header-helper command.
- macOS Keychain: an independent Codex-owned v2 entry.

Runtime/profile files have mode 600, new private directories 700. Keychain is
accessed via Security.framework; the secret is not passed to a subprocess in argv.
Only the MCP runtime invokes `auth_headers.py`: its stdout is the authentication
header and must never be displayed by the agent. Use `check_connection.py` instead.

After a plugin update, run `configure.py --migrate` to refresh the durable
helper scripts. No key re-entry is required. Version 0.5.0
users can stop supplying `SPONGRAM_BRAIN_KEY` after successful setup; this version
does not use it. Updating from 0.5.0 removes its bundled MCP connection on a new
session, avoiding duplicate connections.

```sh
codex plugin marketplace upgrade sponge-theory-codex
codex plugin add spongram-codex@sponge-theory-codex
```

## Diagnose or disconnect

```sh
python3 <plugin-root>/scripts/configure.py --status
python3 <plugin-root>/scripts/check_connection.py
```

Status only checks for a saved profile. The connection check authenticates and
lists tools, but does not read/write memories. It refuses HTTP redirects so the
brain key cannot be forwarded to a different endpoint by the setup probe.

Before uninstalling, ask Codex to disconnect Spongram, or run:

```sh
python3 <plugin-root>/scripts/configure.py --remove
```

This removes the user-level MCP registration, profile and active **Codex-owned**
key. It never deletes a referenced Claude key. Because the connection is registered
separately, uninstalling the plugin alone does not disconnect MCP. Private runtime
scripts contain no secrets and can remain for a later reinstall. Previous keys for
other instance URLs are retained in Keychain; remove them explicitly there when
no longer needed.

## Memory and code map

Version 0.8.0 leaves personas off by default. Run
`python3 <plugin-root>/scripts/configure.py --personas on` or ask Codex to
enable Spongram personas, then start a new session. Use `--personas off` to
disable them. Reconfiguring without this flag preserves the setting.

Map uploads are explicit. The `code_map_*` MCP tools appear only when the
brain holds a map.

The common policy is `shared/spongram/memory.md`. Project identity comes from
`SPONGRAM_PROJECT`, else the nearest `.spongram.json` (`{"project": "<slug>"}`, up
to the git root), else the git repository's name (worktrees use the main
repository), else the directory name. A committed `.spongram.json` gives both
clients the same project without any per-client setting (this is not a secret).

Map queries use MCP without an extractor installation. Explicit map uploads require
Python 3.10+ with `graphifyy==0.8.35` installed in a dedicated environment:

```sh
python3 <plugin-root>/scripts/codemap.py build /path/to/repo
python3 <plugin-root>/scripts/codemap.py update /path/to/repo
```

Uploads read the same Keychain reference, run the shared extractor in process,
and store only map state in `.git/spongram-codemap-codex.json`. Map identity matches
Claude. No Git hook or dependency is installed automatically.

Memory reads send content to Codex and its model provider. Authorized writes and
map uploads send content to the configured Spongram server. The local hooks read memory at the start of operational tasks. They do not capture transcripts. Claude's existing
hooks and their privacy implications remain documented in the Claude README.

## Validation

`python3 scripts/check_spongram_release.py` checks both adapters. Unit/integration
tests cover mocked HTTP JSON/SSE, Keychain reuse/rotation isolation, setup failures,
secret-free files and real isolated Codex config API writes. Manual smoke scripts
exercise a temporary synthetic Keychain credential and auto-closing macOS dialogs.
Live authenticated connectivity and packaging results are recorded in the release
verification file; automated tests do not prove live memory recall.

- [OpenAI MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)
- [Claude plugin user configuration](https://code.claude.com/docs/en/plugins-reference#user-configuration)

## Recall during a session

On opening or resuming a session the plugin identifies Spongram as long-term memory and
names the project. Before an operational prompt, a local hook recognizes deployment,
migration, incident and bug, infrastructure, configuration, architecture, inference,
integration, conventions, project status or prior-decision topics in French and English. It asks the configured brain for relevant project facts. Up to three
dated records are added to the assistant's context. Check current code and runbooks
before acting on historical decisions.

The hook sends predefined topic phrases, recognized technology names and the project
slug to `search_memory_facts`. The user prompt stays on the client. Acknowledgements
and unrelated messages skip lookup. `SPONGRAM_AUTO_RECALL_DISABLED=1` disables the new
prompt lookups. A server that does not confirm the project scope, a missing connection
or an empty result adds no facts. When a configured brain fails to answer (timeout,
refused key, server error), the hook says so in the assistant's context, so that it
searches memory itself instead of assuming there is none. Normal MCP recall remains
available.

Review the plugin hooks in local Codex using `/hooks` or Settings → Hooks, then start a new session. Cloud-orchestrated ChatGPT Work does not execute local plugin hooks.
