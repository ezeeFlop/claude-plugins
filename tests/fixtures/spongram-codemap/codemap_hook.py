"""Install or remove the Spongram block without truncating adjacent git hook content."""

import os
import re
import stat
import sys
import tempfile
from pathlib import Path

START = b"# spongram-codemap-hook\n"
END = b"# fin spongram-codemap-hook\n"
SHELL = b"/bin/bash <<'SPONGRAM_CODEMAP_HOOK'\n"
NO_NEWLINE = b"# Spongram added the preceding newline.\n"


def edit(hook, body_path, action):
    original = hook.read_bytes() if hook.exists() else b""
    start = re.search(rb"(?m)^" + re.escape(START), original)
    body = body_path.read_bytes()
    before, after = original, b""
    if start:
        before = original[: start.start()]
        rest = original[start.end() :]
        if rest.startswith(SHELL):
            end = re.search(rb"(?m)^" + re.escape(END), rest)
            if action == "install" and end:
                return
        else:
            # Released hooks ended at a standalone 'exit 0'. Keep any later user lines,
            # and retain the original bundle's credentials when upgrading its block.
            end = re.search(rb"(?m)^exit 0(?:\n|$)", rest)
            if end:
                body = rest[: end.end()]
        if not end:
            raise SystemExit("Bloc Spongram incomplet dans le hook post-commit.")
        after = rest[end.end() :]
        if not after and rest.startswith(SHELL + NO_NEWLINE):
            before = before[:-1]
    elif action == "remove":
        return

    if action == "remove":
        content = before + after
        lines = content.splitlines()
        if lines and lines[0].startswith(b"#!"):
            lines = lines[1:]
        if not any(line.strip() for line in lines):
            hook.unlink()
            return
    else:
        gate = sys.stdin.buffer.read()
        if not before and not after:
            before = b"#!/bin/sh\n"
        separator_note = b""
        if before and not before.endswith(b"\n"):
            before += b"\n"
            separator_note = NO_NEWLINE
        # Run our bash code in its own shell. A user hook may use /bin/sh and
        # our 'exit 0' must return control to any commands after the block.
        content = (
            before
            + START
            + SHELL
            + separator_note
            + gate
            + b'\ncodemap_enabled "$PWD" || exit 0\n'
            + body.rstrip(b"\n")
            + b"\nSPONGRAM_CODEMAP_HOOK\n"
            + END
            + after
        )

    target = hook.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o700
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.flush()
            os.chmod(tmp.name, mode | 0o100 if action == "install" else mode)
            os.replace(tmp.name, target)
        finally:
            if os.path.exists(tmp.name):
                os.unlink(tmp.name)


if __name__ == "__main__":
    edit(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
