#!/bin/bash
# SessionStart receives one event on stdin. The shared option reader resolves
# the global switch even when Claude has not exported it to this hook.
exec "$(dirname "$0")/run-python.sh" scripts/codemap_hook.py session
