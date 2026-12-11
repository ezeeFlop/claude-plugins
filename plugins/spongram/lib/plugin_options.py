"""Claude Code plugin options, read the way the hooks need them.

Claude Code exports a plugin option to hook subprocesses as
CLAUDE_PLUGIN_OPTION_<KEY> only once the user has saved a value. An option left
at its manifest default is substituted into the MCP server configuration but is
never exported to hooks (checked with Claude Code 2.1.341 on 2026-12-10, with a
throwaway plugin). Every Spongram hook read an empty instance URL and skipped
its work silently: no recall at session start, no recall on prompts, no
capture, no code-map setup, from July to December 2026, while the MCP tools
worked.

``instance_url`` therefore falls back to the default declared in this
plugin's own manifest, once a brain key has been saved (a key is never read
from a file, and without one the hooks stay idle).
The default comes from the manifest the user installed, never from this code,
so a bundle made for another instance falls back to that instance.

Kept compatible with Python 3.9 (macOS /usr/bin/python3 runs the hooks).
"""

import json
import os
import sys
from pathlib import Path


def plugin_root():
    root = os.environ.get("CLAUDE_PLUGIN_ROOT", "")
    return Path(root) if root else Path(__file__).resolve().parents[1]


def option(key, root=None):
    value = os.environ.get("CLAUDE_PLUGIN_OPTION_" + key.upper(), "").strip()
    if value:
        return value
    try:
        manifest = json.loads((Path(root or plugin_root()) / ".claude-plugin" / "plugin.json").read_text())
        spec = manifest["userConfig"][key]
        if spec.get("sensitive"):
            return ""
        default = spec.get("default", "")
        if isinstance(default, bool):
            return str(default).lower()
        return default.strip() if isinstance(default, str) else ""
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def enabled(key, root=None):
    return option(key, root).lower() in {"true", "1", "on", "yes"}


def instance_url(root=None):
    saved = os.environ.get("CLAUDE_PLUGIN_OPTION_INSTANCE_URL", "").strip()
    if saved:
        return saved.rstrip("/")
    # The default is used only by someone who has saved a brain key: an
    # installed but unconfigured plugin must not start calling, capturing or
    # seeding code maps against the default instance without credentials.
    # A saved URL still serves the keyless local sidecar.
    if not os.environ.get("CLAUDE_PLUGIN_OPTION_BRAIN_KEY", "").strip():
        return ""
    return option("instance_url", root).rstrip("/")


if __name__ == "__main__":
    # Shell hooks: PROXY=$(python3 -Es lib/plugin_options.py instance_url)
    if sys.argv[1:] == ["instance_url"]:
        print(instance_url())
    elif sys.argv[1:] in (["code_map"], ["personas"]):
        print(str(enabled(sys.argv[1])).lower())
