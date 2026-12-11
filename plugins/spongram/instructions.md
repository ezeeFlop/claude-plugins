## Claude Code adapter

Use `client=claude-code`. Read the project context injected by SessionStart.
If missing, run `python3 <plugin-root>/lib/project_context.py --client claude-code
--cwd <session-working-directory>` and use its tags.
Connection uses the existing Claude `userConfig` (`instance_url`, `brain_key`).
The SessionStart, Stop, PostToolUse, PreCompact and SessionEnd hooks remain
Claude-specific; do not run them in Codex.

Automatic code maps are off by default. Enable `/plugin configure` → Spongram →
Carte du code for a global default from the next session. Use `/spongram:codemap on`,
`off` or `status` for one repository. A non-empty `SPONGRAM_CODEMAP_DISABLE` or
`~/.spongram/codemap/disabled` forces the map off, including for previously installed hooks.
The `/spongram:recall`, `/spongram:brain-stats`, `/spongram:brain-graph` and
`/spongram:persona` commands remain available. Personas are off by default.
Enable `/plugin configure` → Spongram → Personas and start a new session. Persona tone must respect project
and client instructions. See README for automatic capture and its off switch.
