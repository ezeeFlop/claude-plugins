"""Print the same local project label used by the session's memory hooks."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from project_context import context

if __name__ == "__main__":
    print("Spongram · " + context(os.getcwd(), "claude-code")["project_slug"])
