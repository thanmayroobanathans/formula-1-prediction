"""Claude Code hooks for this repo. Reads the hook event (JSON) on stdin.

pre:  block Edit/Write on published prediction records and the frozen model choice
      (they change only through the pipeline and the gate, not by hand).
post: after an edit, ruff-check a .py file or type-check the site for a site .ts file.
Exit 2 sends stderr back to Claude (blocks the edit for `pre`).
"""
import json
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTECTED = ("predictions/*.json", "reports/final_config.json")


def rel(event: dict) -> str:
    path = Path(event.get("tool_input", {}).get("file_path", ""))
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return ""  # outside the repo


def pre(path: str) -> str | None:
    if any(fnmatch(path, pat) for pat in PROTECTED):
        return (f"{path} is protected: prediction records and reports/final_config.json "
                "change only through the pitwall pipeline and the gate (pitwall-f1 gate).")
    return None


def post(path: str) -> str | None:
    if path.endswith(".py"):
        cmd, cwd = ["ruff", "check", "--quiet", path], ROOT
    elif path.startswith("site/") and path.endswith(".ts"):
        cmd, cwd = ["npx", "--no-install", "tsc", "--noEmit"], ROOT / "site"
    else:
        return None
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return None if res.returncode == 0 else (res.stdout + res.stderr).strip()[-3000:]


def main() -> int:
    path = rel(json.load(sys.stdin))
    problem = (pre if sys.argv[1] == "pre" else post)(path) if path else None
    if problem:
        print(problem, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
