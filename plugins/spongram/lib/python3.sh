# Sourced by the hooks under Git Bash, which Claude Code uses on Windows:
# - "python3" is a Microsoft Store placeholder there: Python is "py" or "python";
# - Python ends its lines with CR LF and writes the ANSI code page;
# - MSYS rewrites arguments that look like Unix paths, even inside JSON.
python3() {
  local python=python
  command -v py >/dev/null 2>&1 && python="py -3"
  (
    set -o pipefail
    MSYS2_ARG_CONV_EXCL='{;[' $python -X utf8 "$@" | tr -d '\r'
  )
}
