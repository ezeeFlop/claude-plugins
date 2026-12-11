# spongram — Claude Code plugin

> **Spongram by Sponge Theory** — mémoire partagée entre clients.

Persistent, cross-session memory + knowledge graph + code-map for Claude Code,
backed by your **Spongram** brain. The plugin is 100% static and carries **no
secret**: it talks directly to your Spongram instance over authenticated
streamable HTTP (`type: http`). Your instance URL and brain key are entered once,
natively, when you enable the plugin.

## What it does

- **Continuous cross-session memory** — what you tell Claude is stored in a
  temporal knowledge graph (Graphiti);
- **Namespaced slash commands** — `/spongram:recall`, `/spongram:brain-stats`,
  `/spongram:brain-graph`;
- **`spongram` skill** — teaches Claude *when* to read/write memory (preferences,
  decisions, facts) and to tag every memory by project;
- **SessionStart hooks** — inject project continuity from message 1 and set up
  the Git post-commit refresh in repositories where the code map is enabled;
- **Memory-capture nudge** — a throttled reminder fired at the end of a turn, and
  right after a `git commit`, when nothing durable has been written for a while.
  Advisory only: it never forces an extra turn, and it makes no network call.
  Disable with `SPONGRAM_NUDGE_DISABLED=1`; tune with `SPONGRAM_NUDGE_GAP` /
  `SPONGRAM_NUDGE_COOLDOWN` (Stop) and `SPONGRAM_NUDGE_COMMIT_GAP` /
  `SPONGRAM_NUDGE_COMMIT_COOLDOWN` (commit);
- **Out-of-band capture** — on context compaction and at session end, a bounded
  tail of the transcript is sent to your brain, which distils the durable facts
  and stores them. Those two moments cannot prompt the assistant at all, so the
  capture does not rely on it: compaction is exactly when context is discarded.
  Runs detached — it never delays a compaction or a session exit — and requires
  `SPONGRAM_DISTILL_ENABLED` on your instance. Disable client-side with
  `SPONGRAM_CAPTURE_DISABLED=1`. Episodes it writes are tagged `capture=auto`.

## Install

From the Sponge Theory marketplace, in Claude Code:

```
/plugin marketplace add ezeeFlop/claude-plugins
/plugin install spongram --marketplace ezeeFlop/claude-plugins
```

## Setup

When you enable the plugin, Claude Code prompts you (native configuration form)
for the connection details. Version 0.8.0 also adds two optional switches:

| Field | Notes |
|---|---|
| **Spongram instance URL** | e.g. `https://spongram.sponge-theory.dev` (or your self-host), without `/mcp`. Default provided. |
| **Brain key (`spt_brain_…`)** | Shown once in the Spongram admin at brain creation. Marked sensitive in Claude configuration. Code-map setup also writes it in plaintext to `~/.spongram/codemap/connection.env` (mode 600) for the Git hook. |
| **Carte du code** | Off by default. Open `/plugin configure` → Spongram → Carte du code to enable automatic updates. The next session applies the global default. |
| **Personas** | Off by default. Open `/plugin configure` → Spongram → Personas and start a new session to connect with persona tools. |

That's it — the MCP server connects automatically with `Authorization: Bearer
<your key>`. Rotate the key any time from the Spongram admin and update it in the
plugin configuration.

### Manual fallback (any Claude Code version)

If your Claude Code build doesn't render the configuration form, add the server
by hand:

```bash
claude mcp add --transport http spongram https://spongram.sponge-theory.dev/mcp \
  --header "Authorization: Bearer spt_brain_…"
```

## Desktop

This public plugin targets **cloud / self-hosted** Spongram instances. Claude
Desktop users get their integration from the Spongram Desktop app itself (its
in-app Connect card), not from this plugin.

## Security

No secret ships in this plugin. Your `spt_brain_…` key is entered via Claude
Code's native `userConfig` (marked `sensitive`; storage depends on the client).
The existing code-map bootstrap persists a plaintext copy in
`~/.spongram/codemap/connection.env` with permissions 600 so Git can authenticate
outside Claude Code. This is not keychain-only storage. Keep this file private;
rotation in Claude refreshes it on the next SessionStart in a main checkout
with the code map enabled. Turning the map off leaves an existing connection
file in place for other repositories that have opted in.

Retrieved memories are transmitted to Claude and its model provider. Automatic
PreCompact/SessionEnd capture sends up to 300 recent user/assistant text turns
(each truncated to 4,000 characters, within a 1.5 MB input tail by default) to
`/v1/memory/distill`. It is not guaranteed to redact secrets. Set
`SPONGRAM_CAPTURE_DISABLED=1` before launching Claude to disable it. Existing
capture behavior is preserved. Codex has no automatic transcript capture.

## Code map

`/spongram:codemap on` enables the map for the current repository and starts
an update. `/spongram:codemap off` disables it and removes the Spongram block
from the post-commit hook. `/spongram:codemap status` shows the global default,
the repository override, the effective state, the hook and the last update.
The override is shared by every worktree. Run `git config --local --unset spongram.codemap`
to follow the global setting again. Open a session in the main checkout to
install its hook. Linked worktrees never publish automatically.

After updating to 0.8.0, open one Claude session to refresh the launcher used
by existing hooks. A non-empty `SPONGRAM_CODEMAP_DISABLE` or a file at
`~/.spongram/codemap/disabled` takes precedence over both settings.

## Personas

Une **persona** est une identité que Claude adopte à la demande : un rôle, une
voix (ton, tutoiement, langue), des règles, des compétences au standard
[Agent Skills](https://agentskills.io) (`SKILL.md`) et une mémoire propre qui
la suit d'un projet à l'autre et de Claude Code à Claude Desktop.

- `/spongram:persona` — liste vos personas ; `/spongram:persona <slug>` en active une.
- Création et édition sur `https://<votre-instance>/v1/personas` (clé `spt_brain_…`).
- **Claude Code n'est jamais dégradé** : par défaut il n'hérite que du ton et de
  la langue, précédés de la règle que les conventions du projet et les
  instructions de développement priment sur la persona. Aucun output style,
  aucune modification de `CLAUDE.md`, des permissions ou de la liste d'outils.

## Support

- Documentation: <https://spongram.sponge-theory.dev>
- Contact: support@sponge-theory.io

## Shared core and Codex

This remains the Claude Code entry at `plugins/spongram`; its manifest, MCP
userConfig and hook events retain their existing interfaces. The Codex adapter
is `plugins/spongram-codex`. Both are built from `shared/spongram` with
`python3 scripts/build_spongram.py`. Use the same brain in both clients.
The project slug comes from `SPONGRAM_PROJECT`, else the nearest `.spongram.json`
(`{"project": "<slug>"}`, up to the git root), else the git repository's name
(worktrees use the main repository), else the directory name; commit a
`.spongram.json` to share one project across folders and both clients.
Client tags identify provenance and never partition recall.

## Recall during a session

On opening or resuming a session the plugin identifies Spongram as long-term memory and
names the project. A line shown to you at startup gives the project and whether the brain
answered: `Spongram · project <slug> · <n> project memories, <g> global`, or
`memory unreachable`. The counts are the brain's own, read once at startup through
`list_project_aliases`: the project's episodes, its aliases' included (named in the line),
and the `global` ones. Before 0.7.2 this line printed how many episodes the recall had
loaded, five at most. A server without `list_project_aliases` gets
`<n> recent project memories loaded` instead of a total.

Claude Code exports a plugin option to hooks only once a value has been saved: an
instance URL left at its default reached the MCP server but not the hooks, which then
skipped recall, capture and code-map setup without a word. Since 0.7.1 the hooks fall back
to the default URL of the installed manifest once a brain key is saved, and stay idle
without one. Before an operational prompt, a local hook recognizes deployment,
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

## Project in Claude Code

The mod shows a line above the prompt alongside other mods: `◆ Spongram`, the project,
its canonical project and aliases when it has some, then the number of project and
`global` memories with a green dot, or in red `memory unreachable`, in yellow
`no instance · /plugin`. Type `/spongram:project` to refresh it immediately and print the
same line in the transcript. Both use the same local resolver as memory recall, including
project overrides and linked worktrees. `unknown project` means the local resolver could
not run. The counts come from a small record the startup hook writes in
`~/.spongram/status/<project>.json` (no key, no memory content): the mod does not contact
the server or change your status line settings. On clients without mods the command remains available as a
regular plugin command. See the [Claude Code mod reference](https://code.claude.com/docs/en/plugins/mods/reference).
