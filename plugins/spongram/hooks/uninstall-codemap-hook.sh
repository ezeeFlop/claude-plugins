#!/bin/bash
# The legacy uninstall command also removes its local extraction state.
set -e
"$(dirname "$0")/codemap-toggle.sh" off
rm -f "$(git rev-parse --git-path spongram-codemap.json)"
