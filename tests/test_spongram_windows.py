"""The Claude Code hooks on Windows, run as Claude Code runs them: the commands of
hooks.json, through Git Bash. Everything is real except the brain, a local stub."""
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/spongram"
BASH = r"C:\Program Files\Git\bin\bash.exe"


class ScriptsStayLf(unittest.TestCase):
    def test_git_never_converts_the_scripts(self):
        rules = (PLUGIN.parents[1] / ".gitattributes").read_text(encoding="utf-8").splitlines()
        self.assertIn("*.sh text eol=lf", rules)

    def test_no_hook_command_calls_python3_itself(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        for groups in hooks.values():
            for hook in (hook for group in groups for hook in group["hooks"]):
                self.assertTrue(hook["command"].startswith('"${CLAUDE_PLUGIN_ROOT}/hooks/'), hook["command"])


class Brain(http.server.ThreadingHTTPServer):
    episodes = [{"content": "Décision : garder l'été — " + "x" * 20_000}] * 5


class Handler(http.server.BaseHTTPRequestHandler):
    def reply(self, value):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(self.server.episodes)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.posts.append((self.path, body))
        method = body.get("method")
        if method == "initialize":
            return self.reply({"jsonrpc": "2.0", "id": body["id"], "result": {"protocolVersion": "2025-03-26"}})
        if method == "tools/call":
            fact = {"uuid": "u", "fact": "Le déploiement passe par le script.", "valid_at": "2026-12-01T00:00:00Z",
                    "attributes": {}, "projects": ["mon-projet"]}
            text = json.dumps({"facts": [fact]}, ensure_ascii=False)
            return self.reply({"jsonrpc": "2.0", "id": body["id"], "result": {"content": [{"type": "text", "text": text}]}})
        self.reply({})

    def log_message(self, *args):
        pass


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class HooksUnderGitBash(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "Zoé M"
        # A user name with a space and an accent, as in C:\\Users\\Zoé M.
        self.plugin = self.home / "plugins/spongram"
        shutil.copytree(PLUGIN, self.plugin)
        self.project = self.home / "Mon Projet"
        self.project.mkdir(parents=True)
        subprocess.run(["git", "-C", str(self.project), "init", "-q"], check=True)
        self.brain = Brain(("127.0.0.1", 0), Handler)
        self.brain.posts = []
        threading.Thread(target=self.brain.serve_forever, daemon=True).start()
        self.addCleanup(self.brain.server_close)
        self.addCleanup(self.brain.shutdown)

    def run_hooks(self, event, **fields):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
               "CLAUDE_PLUGIN_ROOT": str(self.plugin),
               "CLAUDE_PLUGIN_OPTION_INSTANCE_URL": f"http://127.0.0.1:{self.brain.server_port}"}
        output = []
        for hook in hooks[event][0]["hooks"]:
            command = hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(self.plugin))
            done = subprocess.run(
                [BASH, "-c", command], capture_output=True, timeout=120, env=env,
                input=json.dumps({"hook_event_name": event, "session_id": "s", "cwd": str(self.project), **fields}).encode())
            self.assertEqual(0, done.returncode, done.stderr.decode(errors="replace"))
            output.append(done.stdout.decode())
        return output

    def transcript(self):
        path = self.home / "t.jsonl"
        path.write_text("".join(json.dumps({"type": role, "message": {"content": f"été {n} " + "y" * 500}}) + "\n"
                                for n in range(60) for role in ("user", "assistant")), encoding="utf-8")
        return str(path)

    def test_session_start_gives_the_project_and_its_memories(self):
        out = self.run_hooks("SessionStart", source="startup")
        context = json.loads(out[0])["hookSpecificOutput"]["additionalContext"]
        self.assertIn("project=mon-projet ", context)
        self.assertIn("Décision : garder l'été", context)
        self.assertNotIn("\r", context)
        self.assertEqual("", out[1].strip(), "the code map is off by default")

    def test_a_prompt_recalls_the_facts_of_the_project(self):
        self.run_hooks("UserPromptSubmit", prompt="Déploie en production")
        calls = [body for _, body in self.brain.posts if body.get("method") == "tools/call"]
        self.assertEqual({"project": "mon-projet"}, calls[0]["params"]["arguments"]["scope"])

    def test_a_long_conversation_triggers_the_reminder(self):
        [out] = self.run_hooks("Stop", transcript_path=self.transcript())
        self.assertIn("add_memory", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_the_end_of_a_session_is_captured(self):
        self.run_hooks("SessionEnd", transcript_path=self.transcript())
        deadline = time.monotonic() + 30
        while not self.brain.posts and time.monotonic() < deadline:
            time.sleep(0.1)
        [(path, body)] = self.brain.posts
        self.assertEqual("/v1/memory/distill", path)
        self.assertEqual("mon-projet", body["project"])
        self.assertTrue(body["turns"][-1]["text"].startswith("été 59 "))


if __name__ == "__main__":
    unittest.main()
