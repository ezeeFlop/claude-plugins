#!/bin/bash
# SessionStart receives one event on stdin. The shared option reader resolves
# the global switch even when Claude has not exported it to this hook.
exec python3 -Es "$(dirname "$0")/../scripts/codemap_hook.py" session
