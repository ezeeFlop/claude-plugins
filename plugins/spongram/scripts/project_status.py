"""What the status line mod shows: the session's project and what the brain
holds for it, as recorded by the SessionStart hook (lib/brain_status.py).

Prints one JSON object. No network and no key here: a record older than the
session, or none at all, is shown as such by the mod."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from brain_status import read
from project_context import context

if __name__ == "__main__":
    slug = context(os.getcwd(), "claude-code")["project_slug"]
    record = read(slug) or {"state": "pending"}
    locale = (os.environ.get("LC_ALL") or "") + (os.environ.get("LANG") or "")
    print(json.dumps({**record, "project": slug, "lang": "fr" if locale.lower().startswith("fr") else "en"},
                     ensure_ascii=False))
