"""Paywall / reveal-time separation for prediction outputs.

Live pre-race predictions are the paid product, so they never touch the
public repo. Instead this module uses **commit–reveal**:

1. ``commit``: the full prediction JSON (with a random nonce) goes to a
   *private* sink (local dir outside the public repo, a private S3 bucket, or
   a verified-private git repo). Only its SHA-256 goes to the public
   ``commitments.jsonl`` — proof the prediction existed before the race,
   without revealing it.
2. ``reveal_due``: after the session ends plus an embargo, the prediction is
   fetched from the private sink, its hash is checked against the public
   commitment, and it is published to ``public_history_dir``.

Anyone can later verify ``sha256(revealed_bytes) == committed_hash``.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import subprocess
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pitwall_ingest.cache import atomic_write_bytes, atomic_write_json

PUBLIC_MARKER = ".pitwall-public"  # file at the root of the public repo


class PrivacyError(PermissionError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def canonical_bytes(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()


def _git_root(path: Path) -> Path | None:
    for p in [path, *path.parents]:
        if (p / ".git").exists():
            return p
    return None


# ---------------------------------------------------------------------------
# private sinks
# ---------------------------------------------------------------------------

class PrivateSink(ABC):
    @abstractmethod
    def put(self, key: str, data: bytes) -> str: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...


class LocalPrivateSink(PrivateSink):
    """A directory that must not live inside the public repository."""

    def __init__(self, root: Path, public_dir: Path | None = None):
        self.root = Path(os.path.expanduser(str(root))).resolve()
        repo = _git_root(self.root)
        if repo and (repo / PUBLIC_MARKER).exists():
            raise PrivacyError(
                f"{self.root} is inside the public repo {repo}; private predictions must live elsewhere"
            )
        if public_dir is not None:
            pub = Path(public_dir).resolve()
            if self.root == pub or pub in self.root.parents or self.root in pub.parents:
                raise PrivacyError("private prediction dir overlaps the public history dir")

    def put(self, key: str, data: bytes) -> str:
        path = self.root / key
        atomic_write_bytes(path, data)
        os.chmod(path, 0o600)
        return str(path)

    def get(self, key: str) -> bytes:
        return (self.root / key).read_bytes()


class S3PrivateSink(PrivateSink):  # pragma: no cover - needs AWS
    """Private S3 bucket. Refuses to run unless Block Public Access is fully on."""

    def __init__(self, bucket: str, prefix: str = "predictions/"):
        import boto3  # optional extra

        self.s3 = boto3.client("s3")
        self.bucket, self.prefix = bucket, prefix
        cfg = self.s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]
        if not all(cfg.get(k) for k in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")):
            raise PrivacyError(f"s3://{bucket} does not have Block Public Access fully enabled")

    def put(self, key: str, data: bytes) -> str:
        self.s3.put_object(Bucket=self.bucket, Key=self.prefix + key, Body=data,
                           ServerSideEncryption="AES256", ContentType="application/json")
        return f"s3://{self.bucket}/{self.prefix}{key}"

    def get(self, key: str) -> bytes:
        return self.s3.get_object(Bucket=self.bucket, Key=self.prefix + key)["Body"].read()


class GitPrivateSink(PrivateSink):  # pragma: no cover - needs git + GitHub
    """A clone of a **private** GitHub repo; privacy verified via the GitHub API."""

    def __init__(self, repo_dir: Path):
        self.dir = Path(os.path.expanduser(str(repo_dir))).resolve()
        if (self.dir / PUBLIC_MARKER).exists():
            raise PrivacyError(f"{self.dir} is marked public")
        url = subprocess.run(["git", "-C", str(self.dir), "remote", "get-url", "origin"],
                             capture_output=True, text=True, check=True).stdout.strip()
        slug = url.rstrip("/").removesuffix(".git").split("github.com")[-1].lstrip(":/")
        res = subprocess.run(["gh", "api", f"repos/{slug}", "--jq", ".private"], capture_output=True, text=True)
        if res.returncode != 0 or res.stdout.strip() != "true":
            raise PrivacyError(f"could not verify that {slug} is private (gh api said {res.stdout.strip()!r})")

    def put(self, key: str, data: bytes) -> str:
        path = self.dir / key
        atomic_write_bytes(path, data)
        subprocess.run(["git", "-C", str(self.dir), "add", key], check=True)
        subprocess.run(["git", "-C", str(self.dir), "commit", "-m", f"prediction {key}"], check=True)
        subprocess.run(["git", "-C", str(self.dir), "push"], check=True)
        return str(path)

    def get(self, key: str) -> bytes:
        return (self.dir / key).read_bytes()


def make_sink(cfg: dict, public_dir: Path) -> PrivateSink:
    kind = cfg.get("sink", "local")
    if kind == "local":
        return LocalPrivateSink(Path(cfg["local_dir"]), public_dir)
    if kind == "s3":
        return S3PrivateSink(cfg["s3_bucket"], cfg.get("s3_prefix", "predictions/"))
    if kind == "git":
        return GitPrivateSink(Path(cfg["git_repo_dir"]))
    raise ValueError(f"unknown predictions.sink {kind!r}")


# ---------------------------------------------------------------------------
# vault
# ---------------------------------------------------------------------------

class PredictionVault:
    def __init__(self, sink: PrivateSink, public_dir: Path, embargo_hours: float = 2.0):
        self.sink = sink
        self.public_dir = Path(public_dir)
        self.embargo = timedelta(hours=embargo_hours)

    @property
    def commitments_path(self) -> Path:
        return self.public_dir / "commitments.jsonl"

    @property
    def revealed_path(self) -> Path:
        return self.public_dir / "revealed.jsonl"

    def _read_jsonl(self, p: Path) -> list[dict]:
        if not p.exists():
            return []
        return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]

    def _append(self, p: Path, rec: dict) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")

    def commit(self, prediction: dict, *, now: datetime | None = None) -> dict:
        now = now or _now()
        for k in ("season", "round", "session_end_utc"):
            if k not in prediction:
                raise ValueError(f"prediction needs {k!r}")
        session_end = datetime.fromisoformat(str(prediction["session_end_utc"]).replace("Z", "+00:00"))
        if session_end <= now:
            raise ValueError("session already ended; this is not a pre-race prediction")
        pid = f"{prediction['season']}-r{int(prediction['round']):02d}-{now.strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"
        body = {
            **prediction,
            "kind": "pitwall.prediction",
            "prediction_id": pid,
            "created_at": now.isoformat(timespec="seconds"),
            # 128-bit nonce stops anyone brute-forcing the hash over plausible orderings
            "nonce": base64.urlsafe_b64encode(secrets.token_bytes(16)).decode(),
        }
        data = canonical_bytes(body)
        digest = hashlib.sha256(data).hexdigest()
        key = f"{prediction['season']}/{pid}.json"
        location = self.sink.put(key, data)
        rec = {
            "prediction_id": pid,
            "season": prediction["season"],
            "round": prediction["round"],
            "sha256": digest,
            "committed_at": body["created_at"],
            "reveal_after": (session_end + self.embargo).isoformat(timespec="seconds"),
            "key": key,
        }
        self._append(self.commitments_path, rec)
        return {**rec, "private_location": location}

    def reveal_due(self, *, now: datetime | None = None) -> list[dict]:
        now = now or _now()
        done = {r["prediction_id"] for r in self._read_jsonl(self.revealed_path)}
        out = []
        for c in self._read_jsonl(self.commitments_path):
            if c["prediction_id"] in done:
                continue
            if datetime.fromisoformat(c["reveal_after"]) > now:
                continue
            data = self.sink.get(c["key"])
            if hashlib.sha256(data).hexdigest() != c["sha256"]:
                raise PrivacyError(f"{c['prediction_id']}: private copy does not match public commitment")
            dest = self.public_dir / str(c["season"]) / f"{c['prediction_id']}.json"
            atomic_write_bytes(dest, data)  # exact committed bytes, so the hash is verifiable
            rec = {"prediction_id": c["prediction_id"], "revealed_at": now.isoformat(timespec="seconds"),
                   "path": str(dest.relative_to(self.public_dir)), "sha256": c["sha256"]}
            self._append(self.revealed_path, rec)
            out.append(rec)
        return out

    @staticmethod
    def verify(revealed_file: Path, sha256: str) -> bool:
        return hashlib.sha256(Path(revealed_file).read_bytes()).hexdigest() == sha256


def write_status(public_dir: Path, vault: PredictionVault) -> None:
    commits = vault._read_jsonl(vault.commitments_path)
    revealed = vault._read_jsonl(vault.revealed_path)
    atomic_write_json(public_dir / "status.json", {"committed": len(commits), "revealed": len(revealed)})
