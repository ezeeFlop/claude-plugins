"""brain_status: the real counts behind the banner and the status line mod."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import os
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared/spongram/lib"))
import brain_status

PAYLOAD = {
    "aliases": {"wf-proc-rfp-mgmt": ["rfp", "web", "Claude-Outputs"]},
    "projects": [
        {"project": "wf-proc-rfp-mgmt", "episodes": 3057, "canonical": "wf-proc-rfp-mgmt"},
        {"project": "rfp", "episodes": 83, "canonical": "wf-proc-rfp-mgmt"},
        {"project": "web", "episodes": 24, "canonical": "wf-proc-rfp-mgmt"},
        {"project": "Claude-Outputs", "episodes": 2, "canonical": "wf-proc-rfp-mgmt"},
        {"project": "global", "episodes": 539, "canonical": "global"},
        {"project": "spongram", "episodes": 423, "canonical": "spongram"},
        {"project": "bad", "episodes": "x"},
    ],
}


class SummarizeTests(unittest.TestCase):
    def test_a_project_counts_its_aliases_episodes(self):
        self.assertEqual(brain_status.summarize(PAYLOAD, "wf-proc-rfp-mgmt"), {
            "project": "wf-proc-rfp-mgmt", "canonical": "wf-proc-rfp-mgmt",
            "aliases": ["Claude-Outputs", "rfp", "web"], "memories": 3166, "global": 539})

    def test_an_alias_reports_its_canonical_project(self):
        status = brain_status.summarize(PAYLOAD, "rfp")
        self.assertEqual((status["canonical"], status["memories"]), ("wf-proc-rfp-mgmt", 3166))

    def test_a_plain_project_and_an_unknown_one(self):
        self.assertEqual(brain_status.summarize(PAYLOAD, "spongram")["memories"], 423)
        self.assertEqual(brain_status.summarize(PAYLOAD, "new-one")["memories"], 0)
        self.assertEqual(brain_status.summarize({}, "x")["global"], 0)


class FetchTests(unittest.TestCase):
    def test_the_tool_answer_is_summarized_and_failures_give_none(self):
        answer = {"content": [{"type": "text", "text": json.dumps(PAYLOAD)}]}
        connection = lambda client: ("https://x.test/mcp", "k")  # noqa: E731
        self.assertEqual(brain_status.fetch("claude-code", "spongram", call=lambda *a, **k: answer,
                                            connection=connection)["memories"], 423)
        self.assertIsNone(brain_status.fetch("claude-code", "spongram", call=lambda *a, **k: {"isError": True},
                                             connection=connection))

        def boom(*args, **kwargs):
            raise TimeoutError()
        self.assertIsNone(brain_status.fetch("claude-code", "spongram", call=boom, connection=connection))


class RecordTests(unittest.TestCase):
    def test_disabled_session_ignores_a_persona_from_another_client(self):
        with tempfile.TemporaryDirectory() as home:
            with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_PERSONAS="true"):
                brain_status.write("demo", "ok", home=home, persona="writing")
                self.assertEqual(brain_status.read("demo", home)["persona"], "writing")
            with patch.dict(os.environ, CLAUDE_PLUGIN_OPTION_PERSONAS="false"):
                self.assertNotIn("persona", brain_status.read("demo", home))
                brain_status.write("demo", "ok", home=home, persona="writing")
                self.assertNotIn("persona", json.loads(brain_status.path_for("demo", home).read_bytes()))

    def test_round_trip_holds_no_secret_and_stays_in_its_folder(self):
        with tempfile.TemporaryDirectory() as home:
            brain_status.write("spongram", "ok", brain_status.summarize(PAYLOAD, "spongram"), home=home)
            record = brain_status.read("spongram", home=home)
            self.assertEqual((record["state"], record["memories"], record["global"]), ("ok", 423, 539))
            self.assertEqual(set(record), {"project", "state", "updated_at", "canonical", "aliases",
                                           "memories", "global"})
            brain_status.write("spongram", "unreachable", None, home=home)
            self.assertNotIn("memories", brain_status.read("spongram", home=home))
            for bad in ("../x", "a/b", "", "UPPER"):
                brain_status.write(bad, "ok", None, home=home)
                self.assertIsNone(brain_status.read(bad, home=home))
            brain_status.write("spongram", "made-up", None, home=home)
            self.assertEqual(brain_status.read("spongram", home=home)["state"], "unreachable")
            self.assertEqual(sorted(p.name for p in (Path(home) / ".spongram/status").iterdir()),
                             ["spongram.json"])

    def test_the_mod_script_prints_the_record_for_the_current_project(self):
        with tempfile.TemporaryDirectory() as home:
            brain_status.write("demo", "ok", brain_status.summarize(PAYLOAD, "demo"), home=home)
            out = subprocess.run(
                [sys.executable, "-Es", str(ROOT / "plugins/spongram/scripts/project_status.py")],
                cwd=home, text=True, capture_output=True, check=True, timeout=30,
                env={"HOME": home, "SPONGRAM_PROJECT": "demo", "LANG": "fr_FR.UTF-8", "PATH": "/usr/bin:/bin"})
            self.assertEqual(json.loads(out.stdout) | {"updated_at": 0}, {
                "project": "demo", "state": "ok", "canonical": "demo", "aliases": [], "memories": 0,
                "global": 539, "lang": "fr", "updated_at": 0})


if __name__ == "__main__":
    unittest.main()
