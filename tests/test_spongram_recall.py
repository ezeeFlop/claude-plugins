import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared/spongram/lib"))
import task_recall as recall


class Response(io.BytesIO):
    def __init__(self, data=b"", headers=None):
        super().__init__(data)
        self.headers = headers or {}


class RecallTests(unittest.TestCase):
    def test_topic_and_opt_out(self):
        for prompt in ("merci", "sans mémoire déploie", "don't use memory for deployment",
                       "ceci est un exemple ```déploiement```", "https://example.test/deployment"):
            self.assertEqual(recall.query_for(prompt), "")
        query = recall.query_for("Déploie la branche privée-mes-clients en prod via Portainer")
        self.assertIn("deployment", query)
        self.assertIn("portainer", query)
        self.assertNotIn("clients", query)

    def test_registrations_and_offline_start(self):
        codex = ROOT / "plugins/spongram-codex"
        manifest = json.loads((codex / ".codex-plugin/plugin.json").read_text())
        hooks = json.loads((codex / manifest["hooks"]).read_text())["hooks"]
        for name in ("SessionStart", "UserPromptSubmit"):
            cmd = hooks[name][0]["hooks"][0]["command"]
            data = dict(hook_event_name=name, cwd=str(ROOT), prompt="yes")
            run = subprocess.run(cmd, shell=True, check=True, input=json.dumps(data),
                                 capture_output=True, text=True,
                                 env=dict(os.environ, PLUGIN_ROOT=str(codex), SPONGRAM_PROJECT="test-project"))
            if name == "SessionStart":
                out = json.loads(run.stdout)["hookSpecificOutput"]
                self.assertEqual(out["hookEventName"], name)
                self.assertIn("project=test-project", out["additionalContext"])
            else:
                self.assertEqual(run.stdout, "")
        claude_hooks = json.loads((ROOT / "plugins/spongram/hooks/hooks.json").read_text())["hooks"]
        self.assertIn("task_recall.py", claude_hooks["UserPromptSubmit"][0]["hooks"][0]["command"])
        with patch.dict(os.environ, SPONGRAM_AUTO_RECALL_DISABLED="1"), patch.object(recall, "connection_for") as conn:
            self.assertIsNone(recall.hook(dict(hook_event_name="UserPromptSubmit", prompt="deploy"), "codex"))
            conn.assert_not_called()

    def test_project_scope_and_validity(self):
        rows = [dict(fact="expired", invalid_at="2020-12-01T10:00:00Z"),
                dict(fact="invalid", expired_at="unknown"),
                dict(fact="good", valid_at="2025-01-01"), dict(fact="good"),
                dict(fact="two"), dict(fact="three"), dict(fact="four")]
        result = dict(facts=rows, _spongram=dict(scope=dict(all=False, project="spongram")))
        self.assertEqual(recall.scoped_facts(result, "other"), [])
        self.assertEqual(recall.scoped_facts(dict(facts=rows), "spongram"), [])
        found = recall.scoped_facts(result, "spongram")
        self.assertEqual([r["fact"] for r in found], ["good", "two", "three"])
        self.assertEqual(found[0]["date"], "2025-01-01")
        result["_spongram"]["scope"]["all"] = True
        self.assertEqual(recall.scoped_facts(result, "spongram"), [])

    def test_mcp_handshake_and_scoped_sse(self):
        methods = []
        scoped = {"_spongram": {"scope": {"project": "demo", "all": False}}, "facts": [{"fact": "verified"}]}
        def open_url(request, timeout):
            self.assertGreater(timeout, 0)
            if request.get_method() == "DELETE":
                methods.append("DELETE")
                return Response()
            msg = json.loads(request.data)
            methods.append(msg["method"])
            if msg["method"] == "initialize":
                return Response(json.dumps({"id": 1, "result": {"protocolVersion": "2025-03-26"}}).encode(),
                                {"Mcp-Session-Id": "fixture"})
            self.assertEqual(request.get_header("Mcp-session-id"), "fixture")
            if msg["method"] == "notifications/initialized":
                return Response()
            self.assertEqual(msg["params"]["arguments"]["scope"], {"project": "demo"})
            answer = {"id": 2, "result": {"content": [{"type": "text", "text": json.dumps(scoped)}]}}
            return Response(b"event: message\ndata: " + json.dumps(answer).encode() + b"\n\n",
                            {"Content-Type": "text/event-stream"})
        rows = recall.search("https://example.test/mcp", "", "codex", "demo", "procedure", open_url=open_url)
        self.assertEqual(rows[0]["fact"], "verified")
        self.assertEqual(methods, ["initialize", "notifications/initialized", "tools/call", "DELETE"])
        for url in ("http://example.test", "https://user@example.test/mcp", "https://example.test?data=x"):
            with self.assertRaises(ValueError):
                recall.search(url, "", "codex", "demo", "procedure", open_url=open_url)
        self.assertIsNone(recall.NoRedirect().redirect_request(None))
