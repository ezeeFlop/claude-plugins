"""Exercise the installed runner and /bin/bash entry points with an isolated home."""
# The fixtures are byte-for-byte copies from spt/spongram commit 0349809:
# integrations/spongram/templates/claude-code-plugin/plugins/spongram/hooks/codemap-run.sh
# integrations/spongram/templates/claude-code-plugin/plugins/spongram/lib/codemap_hook.py
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/spongram"
HOOKS = PLUGIN / "hooks"
FIXTURES = Path(__file__).parent / "fixtures/spongram-codemap"
MARK = b"# spongram-codemap-hook\n"


class CodeMapOptions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.base = self.home / ".spongram/codemap"
        self.repo = self.home / "a repository"
        self.repo.mkdir()
        self.hook = self.repo / ".git/hooks/post-commit"
        self.log = self.home / "extractor.log"
        self.env = {**os.environ, "HOME": str(self.home), "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_NOSYSTEM": "1", "CLAUDE_PLUGIN_ROOT": str(PLUGIN),
                    "SPONGRAM_CODEMAP_DISABLE": "", "SPONGRAM_CODEMAP_SKIP_BUILD": "",
                    "CLAUDE_PLUGIN_OPTION_CODE_MAP": "", "CLAUDE_PLUGIN_OPTION_INSTANCE_URL": "",
                    "CLAUDE_PLUGIN_OPTION_BRAIN_KEY": ""}
        self.git("init", "-q")

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.repo, env=self.env, text=True).strip()

    def script(self, name, *args, cwd=None, event=None, **env):
        return subprocess.run(["/bin/bash", str(HOOKS / name), *args], env={**self.env, **env},
                              cwd=cwd or self.repo, input=json.dumps(event) if event else "",
                              capture_output=True, text=True, timeout=15, check=True)

    def setup(self, cwd=None, source="startup", **env):
        return self.script("setup-codemap.sh", event={"source": source, "cwd": str(cwd or self.repo)}, **env)

    def toggle(self, *args, **kwargs):
        return self.script("codemap-toggle.sh", *args, **kwargs).stdout

    def fake_extractor(self):
        venv = self.base / "venv"
        (venv / "bin").mkdir(parents=True)
        (venv / ".ready").write_text("graphifyy==0.8.35")
        python = venv / "bin/python"
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/extractor.log"\n')
        python.chmod(0o755)

    def check_run(self, expected, **env):
        self.log.unlink(missing_ok=True)
        result = self.script("codemap-run.sh", "update", str(self.repo), cwd=self.home, **env)
        self.assertEqual((result.stdout, result.stderr), ("", ""))
        self.assertEqual(self.log.exists(), expected)
        if expected:
            self.assertEqual(self.log.read_text().splitlines(), ["-m", "spongram_codemap.cli", "update", str(self.repo)])

    def bundle_edit(self, hook, action, body=None):
        gate = subprocess.check_output(["/bin/bash", "-c", '. "$1"; declare -f codemap_enabled',
                                        "bundle", str(FIXTURES / "codemap-run.sh")], env=self.env)
        subprocess.run([sys.executable, "-Es", str(FIXTURES / "codemap_hook.py"), str(hook),
                        str(body or HOOKS / "post-commit.sh"), action], input=gate, env=self.env, check=True)

    def test_public_runner_and_writer_match_upstream_bytes(self):
        for path in (HOOKS / "codemap-run.sh", PLUGIN / "lib/codemap_hook.py"):
            self.assertEqual(path.read_bytes(), (FIXTURES / path.name).read_bytes())

    def test_fresh_and_legacy_hook_install_match_the_bundle(self):
        before = b"#!/bin/sh\necho before\n"
        after = b"echo after\n# non-UTF8 comment: \xff"
        legacy = MARK + b"#!/bin/bash\n# existing instance settings\necho legacy\nexit 0\n"
        reference = self.home / "reference"
        for original in (before.rstrip(b"\n"), before + legacy + after):
            with self.subTest(original=original):
                reference.write_bytes(original)
                self.hook.write_bytes(original)
                self.bundle_edit(reference, "install")
                self.toggle("on")
                self.assertEqual(self.hook.read_bytes(), reference.read_bytes())
                self.assertIn(b'codemap_enabled "$PWD" || exit 0', self.hook.read_bytes())
                # The per-instance uninstaller can consume the public result.
                self.bundle_edit(self.hook, "remove")
                self.assertEqual(self.hook.read_bytes(), original.replace(legacy, b""))

    def test_bundle_hook_runs_updates_and_is_removed_by_public_plugin(self):
        self.fake_extractor()
        before, after = b"#!/bin/sh\necho before\n", b"echo after\n"
        self.hook.write_bytes(before)
        body = self.home / "instance-body"
        body.write_bytes(b'#!/bin/bash\necho called >> "$HOME/instance-calls"\n'
                         b'"$HOME/.spongram/codemap/codemap-run.sh" update "$PWD"\nexit 0\n')
        self.bundle_edit(self.hook, "install", body)
        with self.hook.open("ab") as stream:
            stream.write(after)
        installed = self.hook.read_bytes()
        self.toggle("on")
        self.assertEqual(self.hook.read_bytes(), installed)
        self.git("-c", "user.name=test", "-c", "user.email=t@t", "commit", "-qm", "update", "--allow-empty")
        self.assertIn("update", self.log.read_text().splitlines())
        disabled = subprocess.run([str(self.hook)], cwd=self.repo, env={**self.env, "SPONGRAM_CODEMAP_DISABLE": "1"},
                                  capture_output=True, text=True, check=True)
        self.assertEqual(disabled.stdout, "before\nafter\n")
        self.assertEqual((self.home / "instance-calls").read_text(), "called\n")
        self.assertIn("Bloc post-commit : absent", self.toggle("off"))
        self.assertEqual(self.hook.read_bytes(), before + after)

    def test_preview_block_can_be_upgraded_or_removed_directly(self):
        before, after = b"#!/bin/sh\necho before", b"echo after\n"
        body = (HOOKS / "post-commit.sh").read_bytes()
        preview = (before + b"\n" + MARK + b"/bin/bash <<'SPONGRAM_CODEMAP'\n"
                   b"# spongram: preceding line had no newline\n" + body
                   + b"SPONGRAM_CODEMAP\n# end spongram-codemap-hook\n")
        self.hook.write_bytes(preview)
        self.setup()
        self.assertEqual(self.hook.read_bytes(), before)
        self.hook.write_bytes(preview + after)
        self.toggle("on")
        reference = self.home / "reference"
        reference.write_bytes(before)
        self.bundle_edit(reference, "install")
        self.assertEqual(self.hook.read_bytes(), reference.read_bytes() + after)
        self.toggle("off")
        self.assertEqual(self.hook.read_bytes(), before + b"\n" + after)

    def test_runner_gate_before_the_extractor(self):
        # Even the bootstrap stays untouched when there is no existing venv.
        self.check_run(False)
        self.assertFalse(self.base.exists())
        self.fake_extractor()
        self.check_run(False)
        marker = self.base / "enabled"
        marker.touch()
        self.check_run(True)
        self.git("config", "--local", "spongram.codemap", "malformed")
        self.check_run(False)
        self.assertIn("Dérogation du dépôt : invalide", self.toggle())
        self.git("config", "--local", "spongram.codemap", "false")
        self.check_run(False)
        marker.unlink()
        self.git("config", "--local", "spongram.codemap", "true")
        self.check_run(True)
        self.check_run(False, SPONGRAM_CODEMAP_DISABLE="0")
        (self.base / "disabled").touch()
        self.check_run(False)

    def test_session_mirrors_the_option_and_refreshes_old_runner_even_outside_git(self):
        self.base.mkdir(parents=True)
        (self.base / "disabled").touch()
        runner = self.base / "codemap-run.sh"
        for value, expected in (("true", True), ("", False)):
            runner.write_text("obsolete")
            self.setup(cwd=self.home, source="resume", CLAUDE_PLUGIN_OPTION_CODE_MAP=value)
            self.assertEqual((self.base / "enabled").exists(), expected)
            self.assertEqual(runner.read_bytes(), (HOOKS / runner.name).read_bytes())
            self.assertTrue(os.access(runner, os.X_OK))

    def test_off_removes_only_the_published_block_and_keeps_state(self):
        old_block = MARK + (HOOKS / "post-commit.sh").read_bytes()
        before = b"#!/usr/bin/env bash\n# an unrelated hook\necho before\n"
        after = b"echo after\n# a non-UTF8 comment: \xff"
        self.hook.write_bytes(before + old_block + after)
        self.hook.chmod(0o751)
        state = self.repo / ".git/spongram-codemap.json"
        state.write_text("{}")
        self.setup()
        self.assertEqual(self.hook.read_bytes(), before + after)
        self.assertEqual(self.hook.stat().st_mode & 0o777, 0o751)
        self.assertTrue(state.exists())
        self.hook.write_bytes(b"echo before" + old_block)
        self.setup()
        self.assertEqual(self.hook.read_bytes(), b"echo before")
        self.hook.write_bytes(b"#!/bin/bash\n" + old_block)
        self.setup()
        self.assertFalse(self.hook.exists())
        self.setup()

    def test_command_on_off_and_status(self):
        self.assertIn("Dérogation du dépôt : non définie", self.toggle())
        self.assertFalse(self.base.exists())
        self.fake_extractor()
        self.hook.write_bytes(b"#!/bin/sh\necho before")
        original = self.hook.read_bytes()
        self.hook.chmod(0o755)
        self.setup(CLAUDE_PLUGIN_OPTION_INSTANCE_URL="https://fixture.invalid")
        self.assertFalse((self.base / "connection.env").exists())
        state = self.repo / ".git/spongram-codemap.json"
        state.write_text("{}")
        os.utime(state, (946728000, 946728000))
        result = self.toggle("on", CLAUDE_PLUGIN_OPTION_INSTANCE_URL="https://fixture.invalid")
        self.assertIn("Option globale : désactivée", result)
        self.assertIn("État effectif : activé", result)
        self.assertIn("Bloc post-commit : installé", result)
        self.assertIn("Dernière mise à jour : 2000-01-01", result)
        self.assertEqual(self.git("config", "--local", "spongram.codemap"), "true")
        deadline = time.monotonic() + 5
        while not self.log.exists() and time.monotonic() < deadline:
            time.sleep(.025)
        self.assertIn("update", self.log.read_text().splitlines())
        self.assertEqual(self.hook.read_bytes().count(MARK), 1)
        self.toggle("on", SPONGRAM_CODEMAP_SKIP_BUILD="1")
        self.assertEqual(self.hook.read_bytes().count(MARK), 1)
        self.assertEqual(self.toggle("status"), result)
        self.assertIn("Bloc post-commit : absent", self.toggle("off"))
        self.assertEqual(self.git("config", "--local", "spongram.codemap"), "false")
        self.assertEqual(self.hook.read_bytes(), original)
        self.setup(CLAUDE_PLUGIN_OPTION_CODE_MAP="true")
        self.assertFalse(MARK in self.hook.read_bytes())
        self.log.unlink()
        self.assertIn("Option globale : activée", self.toggle())
        self.assertIn("État effectif : désactivé", self.toggle())
        self.assertFalse(self.log.exists())

    def test_slash_command_seeds_only_after_an_authorized_on_and_without_shell_credentials(self):
        self.fake_extractor()
        self.setup(CLAUDE_PLUGIN_OPTION_INSTANCE_URL="https://fixture.invalid")
        connection = self.base / "connection.env"
        script = PLUGIN / "scripts/codemap_hook.py"
        def after(command):
            event = {"cwd": str(self.repo), "tool_input": {"command": command}}
            subprocess.run(["python3", "-Es", str(script), "after-command"], input=json.dumps(event),
                           env={**self.env, "CLAUDE_PLUGIN_OPTION_INSTANCE_URL": "https://fixture.invalid"},
                           cwd=self.repo, text=True, capture_output=True, check=True)
        after(f'"{HOOKS}/codemap-toggle.sh" status')
        self.assertFalse(connection.exists())
        self.toggle("on", SPONGRAM_CODEMAP_SKIP_BUILD="1")
        self.assertFalse(connection.exists())
        after(f'SPONGRAM_CODEMAP_SKIP_BUILD=1 "{HOOKS}/codemap-toggle.sh" on')
        self.assertTrue(connection.exists())
        self.assertEqual(connection.stat().st_mode & 0o777, 0o600)
        deadline = time.monotonic() + 5
        while not self.log.exists() and time.monotonic() < deadline:
            time.sleep(.025)
        self.assertIn("update", self.log.read_text().splitlines())

    def test_every_other_bash_command_leaves_silently(self):
        script = PLUGIN / "scripts/codemap_hook.py"
        commands = ["echo l'arbre", "cat <<'EOF'\nit's a heredoc\nEOF", 'echo "open', "", None,
                    f'echo l\'arbre "{HOOKS}/codemap-toggle.sh" on']
        for command in commands:
            with self.subTest(command=command):
                event = {"cwd": str(self.repo), "tool_input": {"command": command}}
                result = subprocess.run(["python3", "-Es", str(script), "after-command"],
                                        input=json.dumps(event), env=self.env, cwd=self.repo,
                                        text=True, capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        self.assertFalse((self.base / "connection.env").exists())

    def test_following_commands_run_and_survive_removal(self):
        self.git("config", "core.hooksPath", ".custom-hooks")
        hook = self.repo / ".custom-hooks/post-commit"
        self.toggle("on")
        with hook.open("ab") as stream:
            stream.write(b"echo after\n")
        result = subprocess.run([str(hook)], env=self.env, cwd=self.repo, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "after\n")
        self.toggle("off")
        self.assertEqual(hook.read_bytes(), b"#!/bin/sh\necho after\n")

    def test_linked_worktree_edits_common_config_and_refuses_install(self):
        self.git("-c", "user.name=test", "-c", "user.email=t@t", "commit", "-qm", "init", "--allow-empty")
        linked = self.home / "linked"
        self.git("worktree", "add", "-qb", "feature", str(linked))
        result = self.script("codemap-toggle.sh", "on", cwd=linked)
        self.assertIn("linked worktree", result.stderr)
        self.assertEqual(self.git("config", "--local", "spongram.codemap"), "true")
        self.assertFalse(self.hook.exists())
        self.setup()
        self.assertTrue(self.hook.is_file())
        self.toggle("off", cwd=linked)
        self.assertEqual(self.git("config", "--local", "spongram.codemap"), "false")
        self.assertFalse(self.hook.exists())
