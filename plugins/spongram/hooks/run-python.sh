#!/bin/bash
# Runs a script of this plugin: run-python.sh lib/task_recall.py claude-code
# hooks.json cannot call python3 itself: on a fresh Windows that name only opens
# the Microsoft Store.
root=$(cd "$(dirname "$0")/.." && pwd) || exit 1
script=$1
shift
case "$OSTYPE" in
  msys* | cygwin*)
    . "$root/lib/python3.sh"
    python3 -Es "$root/$script" "$@"
    exit
    ;;
esac
exec python3 -Es "$root/$script" "$@"
