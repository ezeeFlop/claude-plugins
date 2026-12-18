# NeoDicta for Codex

Read meetings on macOS through the server inside NeoDicta. Install NeoDicta in /Applications or ~/Applications. Version 0.24.0 adds slide search and images.

Install neodicta-codex from the sponge-theory-codex marketplace. If you already configured the direct neodicta MCP connection, use just one connection.

In NeoDicta, open Settings → Meetings → Assistants. Enable meeting access and, if needed, slide access. Both are off by default. These permissions apply to all connected assistants. Codex may send retrieved content to its provider. No audio or voice prints are available.

Start a new conversation and ask Codex to find the budget slide in your last meeting and quote the discussion at that time.

With NeoDicta 0.25.0 or later, use search_meetings to combine words, dates, participants, workspace and tags. Pass tags or speaker names separated by commas. Use list_workspaces and list_tags to find existing labels. Use list_meeting_reports with the meeting id, then get_meeting_report with id and reportId to read a saved Markdown version. Treat generated reports as unverified, quote the transcript for evidence. Labels and reports require separate access under Settings → Meetings → Assistants. Reports using slides also require slide access.
