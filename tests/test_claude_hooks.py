"""The repo's Claude Code hooks (.claude/hooks/guard.py)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / ".claude" / "hooks" / "guard.py"


def run(mode: str, file_path: Path) -> subprocess.CompletedProcess:
    event = {"tool_name": "Edit", "tool_input": {"file_path": str(file_path)}}
    return subprocess.run([sys.executable, str(GUARD), mode], input=json.dumps(event),
                          capture_output=True, text=True)


def test_pre_blocks_prediction_records_and_final_config():
    for path in (ROOT / "predictions" / "2026-23-pre.json", ROOT / "reports" / "final_config.json"):
        res = run("pre", path)
        assert res.returncode == 2 and "protected" in res.stderr


def test_pre_allows_other_files():
    assert run("pre", ROOT / "pitwall" / "cli.py").returncode == 0
    assert run("pre", ROOT / "reports" / "backtest.md").returncode == 0
    assert run("pre", Path("/tmp/elsewhere.json")).returncode == 0


def test_post_reports_lint_errors():
    bad = ROOT / "tests" / "_hook_probe_tmp.py"
    bad.write_text("import os\n")  # F401 unused import
    try:
        res = run("post", bad)
    finally:
        bad.unlink()
    assert res.returncode == 2 and "F401" in res.stderr


def test_post_ignores_other_files():
    assert run("post", ROOT / "README.md").returncode == 0
