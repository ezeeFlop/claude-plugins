"""An instance URL left at its manifest default reaches the hooks.

Claude Code exports a plugin option to hooks only once the user has saved a
value. From July to December 2026 every Spongram hook read an empty URL and
skipped its work silently, while the MCP tools (which do receive the default)
kept working.
"""

import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLAUDE = ROOT / "plugins/spongram"
sys.path.insert(0, str(ROOT / "shared/spongram/lib"))
import plugin_options
import task_recall as recall


def manifest(root, user_config):
    (Path(root) / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (Path(root) / ".claude-plugin/plugin.json").write_text(json.dumps({"userConfig": user_config}))


class OptionTests(unittest.TestCase):
    def test_saved_value_wins_then_manifest_default(self):
        with tempfile.TemporaryDirectory() as root:
            manifest(root, {"instance_url": {"default": "https://brain.example.test/"}})
            with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_INSTANCE_URL="", CLAUDE_PLUGIN_OPTION_BRAIN_KEY="k"):
                self.assertEqual(plugin_options.instance_url(root), "https://brain.example.test")
            with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_INSTANCE_URL="https://saved.example.test"):
                self.assertEqual(plugin_options.instance_url(root), "https://saved.example.test")

    def test_a_sensitive_option_is_never_read_from_the_manifest(self):
        with tempfile.TemporaryDirectory() as root:
            manifest(root, {"brain_key": {"sensitive": True, "default": "spt_brain_x"}})
            with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_BRAIN_KEY=""):
                self.assertEqual(plugin_options.option("brain_key", root), "")

    def test_missing_or_broken_manifest_means_no_instance(self):
        with tempfile.TemporaryDirectory() as root, \
                patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_INSTANCE_URL="", CLAUDE_PLUGIN_OPTION_BRAIN_KEY="k"):
            self.assertEqual(plugin_options.instance_url(root), "")
            (Path(root) / ".claude-plugin").mkdir()
            (Path(root) / ".claude-plugin/plugin.json").write_text("{not json")
            self.assertEqual(plugin_options.instance_url(root), "")
            manifest(root, {"instance_url": {"default": 42}})
            self.assertEqual(plugin_options.instance_url(root), "")

    def test_the_published_manifest_declares_a_default_instance(self):
        with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_INSTANCE_URL="", CLAUDE_PLUGIN_OPTION_BRAIN_KEY="k"):
            self.assertTrue(plugin_options.instance_url(CLAUDE).startswith("https://"))

    def test_without_a_saved_key_the_default_is_not_used(self):
        with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_INSTANCE_URL="", CLAUDE_PLUGIN_OPTION_BRAIN_KEY=""):
            self.assertEqual(plugin_options.instance_url(CLAUDE), "")
        with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_INSTANCE_URL="http://127.0.0.1:8091",
                        CLAUDE_PLUGIN_OPTION_BRAIN_KEY=""):
            self.assertEqual(plugin_options.instance_url(CLAUDE), "http://127.0.0.1:8091")

    def test_hooks_resolve_the_url_through_the_shared_module(self):
        for hook in ("recall-on-start.sh", "memory-capture.sh", "setup-codemap.sh"):
            text = (CLAUDE / "hooks" / hook).read_text()
            self.assertIn("plugin_options.py", text, hook)
        self.assertTrue((CLAUDE / "lib/plugin_options.py").read_bytes()
                        == (ROOT / "shared/spongram/lib/plugin_options.py").read_bytes())


class _Brain(http.server.BaseHTTPRequestHandler):
    status = 200
    seen = []

    def do_GET(self):
        type(self).seen.append((self.path, self.headers.get("Authorization")))
        body = b"[]" if type(self).status == 200 else b'{"detail":"nope"}'
        self.send_response(type(self).status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class SessionStartTests(unittest.TestCase):
    def setUp(self):
        _Brain.seen = []
        self.server = http.server.HTTPServer(("127.0.0.1", 0), _Brain)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def run_hook(self, status):
        _Brain.status = status
        with tempfile.TemporaryDirectory() as temp:
            plugin = Path(temp) / "plugin"
            manifest(plugin, {"instance_url": {"default": f"http://127.0.0.1:{self.server.server_port}"},
                              "brain_key": {"sensitive": True}})
            env = dict(os.environ, HOME=temp, CLAUDE_PLUGIN_ROOT=str(plugin),
                       CLAUDE_PLUGIN_OPTION_INSTANCE_URL="", CLAUDE_PLUGIN_OPTION_BRAIN_KEY="spt_brain_test",
                       SPONGRAM_PROJECT="demo", LANG="en_US.UTF-8", LC_ALL="")
            result = subprocess.run(["bash", str(CLAUDE / "hooks/recall-on-start.sh")],
                                    input=json.dumps({"source": "startup", "cwd": temp}),
                                    text=True, capture_output=True, env=env, check=True, timeout=30)
        out = json.loads(result.stdout)
        self.banner = out["systemMessage"]
        return out["hookSpecificOutput"]["additionalContext"]

    def test_the_default_instance_is_called_with_the_saved_key(self):
        context = self.run_hook(200)
        paths = [path for path, _ in _Brain.seen]
        self.assertIn("/v1/graph/data/episodes?limit=5&project=demo", paths)
        self.assertEqual({auth for _, auth in _Brain.seen}, {"Bearer spt_brain_test"})
        self.assertNotIn("unreachable", context)
        self.assertEqual(self.banner, "Spongram · project demo · 0 project memories, 0 global")

    def test_a_refused_recall_is_said_and_not_retried_five_times(self):
        context = self.run_hook(401)
        self.assertIn("Spongram memory unreachable at session start", context)
        self.assertIn("scope.project=demo", context)
        self.assertIn("project=demo", context)
        self.assertEqual(len(_Brain.seen), 1)
        self.assertEqual(self.banner, "Spongram · project demo · memory unreachable (automatic recall failed)")


class UnconfiguredProfileTests(unittest.TestCase):
    """Installed, nothing saved: the real manifest's default must stay unused."""

    def test_the_hooks_stay_idle(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            env = dict(os.environ, HOME=temp, CLAUDE_PLUGIN_ROOT=str(CLAUDE),
                       CLAUDE_PLUGIN_OPTION_INSTANCE_URL="", CLAUDE_PLUGIN_OPTION_BRAIN_KEY="",
                       SPONGRAM_PROJECT="demo", SPONGRAM_CODEMAP_SKIP_BUILD="1", LANG="en_US.UTF-8")
            event = json.dumps({"source": "startup", "cwd": str(repo)})
            start = subprocess.run(["bash", str(CLAUDE / "hooks/recall-on-start.sh")], input=event,
                                   text=True, capture_output=True, env=env, check=True, timeout=30)
            context = json.loads(start.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertNotIn("unreachable", context)
            self.assertNotIn("Global memory", context)
            self.assertIn("no instance configured", json.loads(start.stdout)["systemMessage"])
            subprocess.run(["bash", str(CLAUDE / "hooks/setup-codemap.sh")], input=event,
                           text=True, capture_output=True, env=env, check=True, timeout=30)
            self.assertFalse((Path(temp) / ".spongram/codemap/connection.env").exists())
            capture = subprocess.run(["bash", str(CLAUDE / "hooks/memory-capture.sh")],
                                     input=json.dumps({"hook_event_name": "SessionEnd", "cwd": str(repo)}),
                                     text=True, capture_output=True, env=env, check=True, timeout=30)
            self.assertEqual(capture.stdout, "")
            with patch.dict(os.environ, CLAUDE_PLUGIN_ROOT=str(CLAUDE), CLAUDE_PLUGIN_OPTION_INSTANCE_URL="",
                            CLAUDE_PLUGIN_OPTION_BRAIN_KEY="", SPONGRAM_PROJECT="demo"):
                self.assertIsNone(recall.hook(dict(hook_event_name="UserPromptSubmit",
                                                   prompt="redeploy to production", cwd=str(repo)),
                                              "claude-code"))


class PromptRecallTests(unittest.TestCase):
    def test_a_failed_search_is_said(self):
        event = dict(hook_event_name="UserPromptSubmit", prompt="redeploy to production", cwd=str(ROOT))
        with patch.dict(os.environ, SPONGRAM_PROJECT="demo"), \
                patch.object(recall, "connection_for", return_value=("https://x.test/mcp", "")), \
                patch.object(recall, "search", side_effect=TimeoutError()):
            out = recall.hook(event, "claude-code")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("automatic recall failed for project=demo (TimeoutError)", out)
        self.assertIn("scope.project=demo", out)

    def test_an_unconfigured_client_stays_quiet(self):
        event = dict(hook_event_name="UserPromptSubmit", prompt="redeploy to production", cwd=str(ROOT))
        with patch.dict(os.environ, SPONGRAM_PROJECT="demo"), \
                patch.object(recall, "connection_for", side_effect=ValueError("Missing instance")):
            self.assertIsNone(recall.hook(event, "codex"))

    def test_more_working_prompts_trigger_a_recall(self):
        for prompt in ("corrige le bug de capture", "configure le serveur ssh", "la stack plante en prod",
                       "the nginx reverse proxy returns an error"):
            self.assertTrue(recall.query_for(prompt), prompt)
        for prompt in ("merci", "oui", "continue"):
            self.assertEqual(recall.query_for(prompt), "", prompt)


if __name__ == "__main__":
    unittest.main()
