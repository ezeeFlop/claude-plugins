"""Reconcile the Claude code-map option, the repository override and its Git hook."""
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
HOOKS = PLUGIN / "hooks"
BASE = Path.home() / ".spongram/codemap"
sys.path.insert(0, str(PLUGIN / "lib"))
import plugin_options

MARK = b"# spongram-codemap-hook\n"
END = b"# end spongram-codemap-hook\n"
ADDED_NEWLINE = b"# spongram: preceding line had no newline\n"
LEGACY_HEADER = b"#!/usr/bin/env bash\n# graphify-style detached code-map refresh."
LEGACY_END = b") &\nexit 0\n"
# The old installer appended its marker without checking for a trailing newline.
BLOCK_START = re.compile(b"(?:^" + MARK + b"|" + MARK + b"(?=" + re.escape(LEGACY_HEADER) + b"))", re.MULTILINE)


def replace(path, data, mode):
    """Publish a complete file, including its permissions, to concurrent readers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as tmp:
            tmp.write(data)
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def sync_file(source, target, mode):
    data = source.read_bytes()
    if target.is_file() and target.read_bytes() == data and stat.S_IMODE(target.stat().st_mode) == mode:
        return
    replace(target, data, mode)


def remove_block(data, match):
    start, body = match.span()
    if data.startswith(LEGACY_HEADER, body):
        # Both published pre-0.8 bodies finish their detached job this way.
        terminator = LEGACY_END
    else:
        terminator = END
    end = data.find(terminator, body)
    if end < 0:
        # Never truncate an unrecognised hook or consume a user's trailing commands.
        raise ValueError("Bloc Spongram incomplet dans le hook post-commit.")
    if data.startswith(ADDED_NEWLINE, body) and start and end + len(terminator) == len(data):
        start -= 1
    return data[:start] + data[end + len(terminator):]


def edit_hook(hook, install):
    # Keep a symlink to a user-managed hook intact when editing its contents.
    target = hook.resolve()
    data = target.read_bytes() if target.exists() else b""
    match = BLOCK_START.search(data)
    if bool(match) == install:
        return
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o755
    if install:
        prefix = data or b"#!/bin/sh\n"
        marker = MARK
        if not prefix.endswith(b"\n"):
            prefix += b"\n"
            marker += ADDED_NEWLINE
        # The existing hook may use /bin/sh. Keep Bash and its exit statements
        # inside our block so user commands appended later still run.
        block = b"/bin/bash <<'SPONGRAM_CODEMAP'\n" + (HOOKS / "post-commit.sh").read_bytes()
        replace(target, prefix + marker + block + b"SPONGRAM_CODEMAP\n" + END, mode | 0o100)
    else:
        rest = remove_block(data, match)
        lines = rest.splitlines()
        if lines and lines[0].startswith(b"#!"):
            lines = lines[1:]
        if not any(line.strip() for line in lines) and not hook.is_symlink():
            target.unlink(missing_ok=True)
        else:
            replace(target, rest, mode)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, check=True).stdout.rstrip("\n")


def save_connection():
    url = plugin_options.instance_url()
    if url:
        key = plugin_options.option("brain_key")
        data = f"SPONGRAM_BASE_URL={shlex.quote(url)}\nSPONGRAM_BRAIN_KEY={shlex.quote(key)}\n"
        replace(BASE / "connection.env", data.encode(), 0o600)
        return True
    return False


def status(repo, hook, state, enabled):
    global_on = (BASE / "enabled").is_file()
    try:
        override = {"true": "activée", "false": "désactivée"}[git(repo, "config", "--local", "--bool",
                                                                  "--get", "spongram.codemap")]
    except subprocess.CalledProcessError:
        override = "non définie (suit l’option globale)"
    installed = hook.is_file() and BLOCK_START.search(hook.read_bytes())
    updated = (datetime.fromtimestamp(state.stat().st_mtime).astimezone().isoformat(timespec="seconds")
               if state.is_file() else "aucune")
    print("Option globale :", "activée" if global_on else "désactivée")
    print("Dérogation du dépôt :", override)
    print("État effectif :", "activé" if enabled else "désactivé")
    print("Bloc post-commit :", "installé" if installed else "absent")
    print("Dernière mise à jour :", updated)


def main(action):
    session = action == "session"
    cwd = Path.cwd()
    after_command = action == "after-command"
    if session or after_command:
        event = json.load(sys.stdin)
        if session and event.get("source") not in {"startup", "resume", "clear", "compact"}:
            return
        if after_command:
            # Only a plugin hook receives userConfig secrets. The slash command
            # uses Bash to opt in first, then this scoped hook seeds the map.
            words = shlex.split(event.get("tool_input", {}).get("command", ""))
            if len(words) != 3 or words[0] != "SPONGRAM_CODEMAP_SKIP_BUILD=1" or words[2] != "on":
                return
            script = words[1].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))
            if Path(script).resolve() != HOOKS / "codemap-toggle.sh":
                return
        if event.get("cwd") and Path(event["cwd"]).is_dir():
            cwd = Path(event["cwd"])
    if action != "status":
        sync_file(HOOKS / "codemap-run.sh", BASE / "codemap-run.sh", 0o755)
    if session:
        marker = BASE / "enabled"
        if plugin_options.enabled("code_map"):
            marker.touch()
        else:
            marker.unlink(missing_ok=True)
    try:
        repo = Path(git(cwd, "rev-parse", "--show-toplevel"))
    except subprocess.CalledProcessError:
        if session:
            return
        raise ValueError("Cette commande nécessite un dépôt Git.") from None

    if action in ("on", "off"):
        git(repo, "config", "--local", "spongram.codemap", "true" if action == "on" else "false")
    if after_command and git(repo, "config", "--local", "--bool", "--get", "spongram.codemap") != "true":
        return
    enabled = subprocess.run(["/bin/bash", str(HOOKS / "codemap-run.sh"), "--enabled", str(repo)]).returncode == 0
    # Resolve relative paths against the working tree for Git versions before 2.31.
    common = (repo / git(repo, "rev-parse", "--git-common-dir")).resolve()
    linked = common != (repo / git(repo, "rev-parse", "--git-dir")).resolve()
    hook = repo / git(repo, "rev-parse", "--git-path", "hooks/post-commit")
    state = common / "spongram-codemap.json"

    if action != "status":
        if not enabled:
            edit_hook(hook, False)
        elif linked:
            print(f"[spongram-codemap] code map not installed in a linked worktree ({repo})", file=sys.stderr)
        else:
            configured = save_connection()
            for source in (PLUGIN / "lib/spongram_codemap").glob("*.py"):
                sync_file(source, BASE / "lib/spongram_codemap" / source.name, 0o644)
            edit_hook(hook, True)
            if (not os.environ.get("SPONGRAM_CODEMAP_SKIP_BUILD") and (configured or action == "on")
                    and (BASE / "connection.env").is_file()
                    and (action in ("on", "after-command") or not state.exists())):
                with (BASE / "last.log").open("ab") as log:
                    subprocess.Popen(["/bin/bash", str(HOOKS / "post-commit.sh")], cwd=repo,
                                     stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    if not (session or after_command):
        status(repo, hook, state, enabled)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"[spongram-codemap] {error}", file=sys.stderr)
        sys.exit(0 if sys.argv[1] == "session" else 1)
