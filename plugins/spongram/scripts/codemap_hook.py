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
PREVIEW_SHELL = b"/bin/bash <<'SPONGRAM_CODEMAP'\n"
PREVIEW_END = b"SPONGRAM_CODEMAP\n# end spongram-codemap-hook\n"
PREVIEW_NEWLINE = b"# spongram: preceding line had no newline\n"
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


def write_block(hook, body, action, gate):
    subprocess.run([sys.executable, "-Es", str(PLUGIN / "lib/codemap_hook.py"),
                    str(hook), str(body), action], input=gate, check=True)


def migrate_public_block(hook, before, rest, action, gate):
    """Handle the 6aab189 heredoc or a pre-0.8 marker glued to user text."""
    if rest.startswith(PREVIEW_SHELL):
        rest = rest[len(PREVIEW_SHELL):]
        if rest.startswith(PREVIEW_NEWLINE):
            before, rest = before[:-1], rest[len(PREVIEW_NEWLINE):]
        old_body, end, after = rest.partition(PREVIEW_END)
    else:
        old_body, end, after = rest.partition(LEGACY_END)
        old_body += end
    if not end:
        raise ValueError("Bloc Spongram incomplet dans le hook post-commit.")
    # Let the bundle writer restore the boundaries and original body in a
    # private directory so Git sees only the completed edit.
    with tempfile.TemporaryDirectory() as temp:
        staged, saved_body = Path(temp) / "post-commit", Path(temp) / "body"
        staged.write_bytes(before)
        saved_body.write_bytes(old_body)
        write_block(staged, saved_body, "install", gate)
        with staged.open("ab") as stream:
            stream.write(after)
        if action == "remove":
            write_block(staged, saved_body, "remove", gate)
        if staged.exists():
            mode = stat.S_IMODE(hook.stat().st_mode)
            replace(hook.resolve(), staged.read_bytes(), mode | 0o100 if action == "install" else mode)
        else:
            hook.unlink()


def edit_hook(hook, action, gate):
    data = hook.read_bytes() if hook.exists() else b""
    match = BLOCK_START.search(data)
    if match:
        before, rest = data[:match.start()], data[match.end():]
        if rest.startswith(PREVIEW_SHELL) or (before and not before.endswith(b"\n")):
            migrate_public_block(hook, before, rest, action, gate)
            return
    elif action == "remove":
        return
    write_block(hook, HOOKS / "post-commit.sh", action, gate)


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
    except subprocess.CalledProcessError as error:
        override = "non définie (suit l’option globale)" if error.returncode == 1 else "invalide (carte désactivée)"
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
            command = str(event.get("tool_input", {}).get("command") or "")
            # This runs after EVERY Bash call: any other command leaves at once,
            # unparsed. Heredocs and stray apostrophes are not valid shlex input.
            if "codemap-toggle.sh" not in command:
                return
            try:
                words = shlex.split(command)
            except ValueError:
                return
            if len(words) != 3 or words[0] != "SPONGRAM_CODEMAP_SKIP_BUILD=1" or words[2] != "on":
                return
            script = words[1].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))
            if Path(script).resolve() != HOOKS / "codemap-toggle.sh":
                return
        if event.get("cwd") and Path(event["cwd"]).is_dir():
            cwd = Path(event["cwd"])
    if action != "status":
        sync_file(HOOKS / "codemap-run.sh", BASE / "codemap-run.sh", 0o755)
    menu = []
    if session:
        marker = BASE / "enabled"
        global_on = plugin_options.enabled("code_map")
        menu = ["true" if global_on else "false"]
        if global_on:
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
    # Bash prints the same function declaration that the bundle embeds in its
    # hooks, and returns the effective state for this checkout.
    gate = subprocess.run(["/bin/bash", "-c", '. "$1" || exit 1; shift; declare -f codemap_enabled; codemap_enabled "$@"',
                           "spongram", str(HOOKS / "codemap-run.sh"), str(repo), *menu], stdout=subprocess.PIPE)
    enabled = gate.returncode == 0
    # Resolve relative paths against the working tree for Git versions before 2.31.
    common = (repo / git(repo, "rev-parse", "--git-common-dir")).resolve()
    linked = common != (repo / git(repo, "rev-parse", "--git-dir")).resolve()
    hook = repo / git(repo, "rev-parse", "--git-path", "hooks/post-commit")
    state = common / "spongram-codemap.json"

    if action != "status":
        if not enabled:
            edit_hook(hook, "remove", gate.stdout)
        elif linked:
            print(f"[spongram-codemap] code map not installed in a linked worktree ({repo})", file=sys.stderr)
        else:
            configured = save_connection()
            for source in (PLUGIN / "lib/spongram_codemap").glob("*.py"):
                sync_file(source, BASE / "lib/spongram_codemap" / source.name, 0o644)
            edit_hook(hook, "install", gate.stdout)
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
