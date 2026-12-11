#!/bin/bash
set -u
action=${1:-status}
case "$#:$action" in
  0:status|1:on|1:off|1:status) ;;
  *) echo "Usage : /spongram:codemap on|off|status" >&2; exit 2 ;;
esac
exec python3 -Es "$(dirname "$0")/../scripts/codemap_hook.py" "$action"
