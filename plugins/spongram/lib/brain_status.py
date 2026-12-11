"""What the brain holds for this project: real counts, aliases, connection state.

Until 0.7.2 the SessionStart banner printed how many episodes its recall had
fetched (``limit=5``) as if it were the project's memory: « 5 project
memories, 5 global » for a project holding 423. ``list_project_aliases``
returns every ``project=`` tag with its episode count and the alias map, in one
call, so the banner and the status line can say what the brain really holds.

The SessionStart hook runs this module (in parallel with its recall) and then
records the outcome with :func:`write`. The status line mod only reads that
record: it has no network access and never sees the brain key. The record holds
no secret.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plugin_options

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,99}")
STATES = ("ok", "unreachable", "unconfigured")


def summarize(payload, project):
    """Counts for ``project``, its canonical project and every alias of it."""
    alias_map = payload.get("aliases") if isinstance(payload.get("aliases"), dict) else {}
    counts = {}
    for row in payload.get("projects") or []:
        if isinstance(row, dict) and isinstance(row.get("project"), str):
            try:
                counts[row["project"]] = int(row.get("episodes") or 0)
            except (TypeError, ValueError):
                pass
    canonical = project
    for target, aliases in alias_map.items():
        if isinstance(aliases, list) and project in aliases:
            canonical = target
    aliases = sorted(a for a in alias_map.get(canonical) or [] if isinstance(a, str))
    return {
        "project": project,
        "canonical": canonical,
        "aliases": aliases,
        "memories": counts.get(canonical, 0) + sum(counts.get(a, 0) for a in aliases),
        "global": counts.get("global", 0),
    }


def fetch(client, project, call=None, connection=None):
    """``summarize`` of the brain's answer, or ``None`` when it gives no counts
    (an older server without ``list_project_aliases``, or any failure)."""
    from task_recall import call_tool, connection_for

    try:
        url, key = (connection or connection_for)(client)
        result = (call or call_tool)(url, key, client, "list_project_aliases", {}, seconds=4.0)
        if result.get("isError"):
            return None
        for item in result.get("content", []):
            if item.get("type") == "text":
                return summarize(json.loads(item["text"]), project)
    except Exception:
        return None
    return None


def path_for(project, home=None):
    if not SLUG.fullmatch(project or ""):
        return None
    return Path(home or os.path.expanduser("~")) / ".spongram/status" / f"{project}.json"


def persona_slug(value):
    if isinstance(value, str) and SLUG.fullmatch(value) and plugin_options.enabled("personas"):
        return value


def write(project, state, counts=None, home=None, persona=None):
    """Record what the status line shows for ``project``; never raises."""
    target = path_for(project, home)
    if target is None or state not in STATES:
        return
    record = {"project": project, "state": state, "updated_at": int(time.time())}
    if state == "ok" and counts:
        record.update({k: counts[k] for k in ("canonical", "aliases", "memories", "global")})
    if state == "ok" and persona_slug(persona):
        record["persona"] = persona
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(record, ensure_ascii=False))
        os.replace(temp, target)
    except OSError:
        pass


def read(project, home=None):
    target = path_for(project, home)
    try:
        record = json.loads(target.read_text()) if target else None
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("state") not in STATES:
        return None
    # Another session or client can have written this shared status file.
    result = {k: record[k] for k in ("project", "state", "updated_at", "canonical",
                                     "aliases", "memories", "global") if k in record}
    if persona_slug(record.get("persona")):
        result["persona"] = record["persona"]
    return result


if __name__ == "__main__":
    if len(sys.argv) == 3 and SLUG.fullmatch(sys.argv[2]):
        print(json.dumps(fetch(sys.argv[1], sys.argv[2])))
