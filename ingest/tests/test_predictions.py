"""Commit-reveal separation of paid predictions."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from pitwall_ingest.predictions import (
    PUBLIC_MARKER,
    LocalPrivateSink,
    PredictionVault,
    PrivacyError,
)

NOW = datetime(2026, 5, 1, 12, tzinfo=timezone.utc)
PRED = {"season": 2026, "round": 6, "session_end_utc": "2026-05-03T21:30:00Z",
        "win_prob": {"lando-norris": 0.31, "oscar-piastri": 0.27}}


@pytest.fixture
def vault(tmp_path):
    public = tmp_path / "public_repo" / "history"
    (tmp_path / "public_repo").mkdir()
    return PredictionVault(LocalPrivateSink(tmp_path / "private", public), public, embargo_hours=2)


def test_commit_publishes_only_a_hash(vault, tmp_path):
    rec = vault.commit(PRED, now=NOW)
    public_text = "".join(p.read_text() for p in vault.public_dir.rglob("*") if p.is_file())
    assert rec["sha256"] in public_text
    assert "lando-norris" not in public_text and "win_prob" not in public_text
    private = list((tmp_path / "private").rglob("*.json"))
    assert len(private) == 1 and "lando-norris" in private[0].read_text()
    assert oct(private[0].stat().st_mode)[-3:] == "600"


def test_reveal_waits_for_embargo_then_verifies(vault):
    rec = vault.commit(PRED, now=NOW)
    assert vault.reveal_due(now=datetime(2026, 5, 3, 22, 0, tzinfo=timezone.utc)) == []  # +30 min
    out = vault.reveal_due(now=datetime(2026, 5, 3, 23, 31, tzinfo=timezone.utc))
    assert [r["prediction_id"] for r in out] == [rec["prediction_id"]]
    revealed = vault.public_dir / out[0]["path"]
    assert PredictionVault.verify(revealed, rec["sha256"])
    assert json.loads(revealed.read_text())["win_prob"]["lando-norris"] == 0.31
    assert vault.reveal_due(now=datetime(2026, 5, 4, tzinfo=timezone.utc)) == []  # idempotent


def test_tampered_private_copy_is_refused(vault, tmp_path):
    vault.commit(PRED, now=NOW)
    p = next((tmp_path / "private").rglob("*.json"))
    p.write_text(p.read_text().replace("0.31", "0.99"))
    with pytest.raises(PrivacyError):
        vault.reveal_due(now=NOW + timedelta(days=5))


def test_post_session_commit_rejected(vault):
    with pytest.raises(ValueError, match="already ended"):
        vault.commit(PRED, now=datetime(2026, 5, 4, tzinfo=timezone.utc))


def test_private_dir_inside_public_repo_rejected(tmp_path):
    repo = tmp_path / "pitwall-f1"
    (repo / ".git").mkdir(parents=True)
    (repo / PUBLIC_MARKER).write_text("")
    with pytest.raises(PrivacyError):
        LocalPrivateSink(repo / "predictions")


def test_private_dir_overlapping_public_history_rejected(tmp_path):
    with pytest.raises(PrivacyError):
        LocalPrivateSink(tmp_path / "pub" / "secret", tmp_path / "pub")


def test_nonce_makes_identical_predictions_hash_differently(vault):
    a = vault.commit(PRED, now=NOW)["sha256"]
    b = vault.commit(PRED, now=NOW)["sha256"]
    assert a != b
