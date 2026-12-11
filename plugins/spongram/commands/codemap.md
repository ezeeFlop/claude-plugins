---
description: Affiche ou change le réglage de la carte du code pour ce dépôt.
argument-hint: "[on|off|status]"
disable-model-invocation: true
---

Read the argument in `$ARGUMENTS`. Run the matching literal command in Bash in the current repository and show its output verbatim.

- Empty or `status` — `"${CLAUDE_PLUGIN_ROOT}/hooks/codemap-toggle.sh" status`
- `on` — `SPONGRAM_CODEMAP_SKIP_BUILD=1 "${CLAUDE_PLUGIN_ROOT}/hooks/codemap-toggle.sh" on`
- `off` — `"${CLAUDE_PLUGIN_ROOT}/hooks/codemap-toggle.sh" off`

For any other argument, print `Usage : /spongram:codemap on|off|status` and stop.

The command's PostToolUse hook starts the update with the plugin connection once Bash has enabled the repository.
