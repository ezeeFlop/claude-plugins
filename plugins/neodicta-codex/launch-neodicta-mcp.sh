#!/bin/sh
# Starts NeoDicta's read-only MCP server, the program inside the installed app
# (NeoDicta.app/Contents/MacOS/neodicta-mcp), with the arguments it was given.
# Used by the Claude Code plugin and the Claude Desktop extension (MCPB): they ship
# this script, never the server itself, so the server is always the app's own.
#
# Looks in /Applications, then ~/Applications. NEODICTA_APP=/path/to/NeoDicta.app
# uses that app only. Standard output belongs to the protocol: a failure is one line
# on standard error, then exit 1.

helper="Contents/MacOS/neodicta-mcp"

if [ -n "${NEODICTA_APP:-}" ]; then
    if [ -x "${NEODICTA_APP}/${helper}" ]; then
        exec "${NEODICTA_APP}/${helper}" "$@"
    fi
    echo "NeoDicta's MCP server was not found in ${NEODICTA_APP} (set by NEODICTA_APP), or that NeoDicta is older than 0.14.0." >&2
    exit 1
fi

for app in "/Applications/NeoDicta.app" "${HOME}/Applications/NeoDicta.app"; do
    if [ -x "${app}/${helper}" ]; then
        exec "${app}/${helper}" "$@"
    fi
done

echo "NeoDicta is not installed in /Applications, or it is older than 0.14.0. Install or update NeoDicta, then try again." >&2
exit 1
