---
name: persona
description: List this brain's personas, or activate one by slug (replaces the active persona).
argument-hint: "[slug]"
---

If the Spongram persona tools are unavailable, tell the user that personas are off by default. To enable them, open `/plugin configure` → Spongram → Personas and start a new session so MCP reconnects with the new setting. Stop there.

If `$ARGUMENTS` is empty, call the `list_personas` tool from the `spongram` MCP server and present the personas (slug, name, one-line role, voice) and which one is active. Do not activate anything.

If the user supplied a slug, call `activate_persona` with that slug, then adopt the returned block for this session. The project's conventions and coding instructions take precedence over the persona. If the tool reports an unknown slug, show the available slugs from its error message.
