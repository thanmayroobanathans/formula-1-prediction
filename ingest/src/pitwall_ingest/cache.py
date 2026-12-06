"""HTTP response cache and the idempotency manifest.

* ``HttpCache``: content-addressed on-disk cache for GET requests. Finished
  historical sessions never change, so they are cached forever; recent
  data can be given a TTL.
* ``Manifest``: records, per pipeline step, a fingerprint of its inputs and
  config. Re-running a command with the same fingerprint is a no-op, which is
  what makes ``sync``/``clean``/``export`` idempotent.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlencode

import httpx

from pitwall_ingest.endpoints import assert_endpoint_allowed


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while data := f.read(chunk):
            h.update(data)
    return h.hexdigest()


def fingerprint(obj: Any) -> str:
    return sha256_bytes(json.dumps(obj, sort_keys=True, default=str).encode())[:16]


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, obj: Any) -> None:
    atomic_write_bytes(path, json.dumps(obj, indent=2, sort_keys=True, default=str).encode())


@dataclass
class HttpCache:
    root: Path
    default_ttl_s: float | None = None  # None = forever
    min_interval_s: float = 0.0  # politeness throttle between network calls
    timeout_s: float = 30.0
    _last_call: float = 0.0

    def _key(self, url: str, params: dict | None) -> Path:
        q = urlencode(sorted((params or {}).items()))
        digest = sha256_bytes(f"{url}?{q}".encode())
        return self.root / digest[:2] / f"{digest}.json"

    def get_json(
        self,
        url: str,
        params: dict | None = None,
        *,
        headers: dict | None = None,
        ttl_s: float | None = ...,  # type: ignore[assignment]
        client: httpx.Client | None = None,
    ) -> Any:
        assert_endpoint_allowed(url)
        ttl = self.default_ttl_s if ttl_s is ... else ttl_s
        path = self._key(url, params)
        if path.exists():
            age = time.time() - path.stat().st_mtime
            if ttl is None or age < ttl:
                return json.loads(path.read_text())["body"]
        wait = self.min_interval_s - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        own = client is None
        client = client or httpx.Client(timeout=self.timeout_s, follow_redirects=True)
        try:
            resp = client.get(url, params=params, headers=headers)
            self._last_call = time.monotonic()
            resp.raise_for_status()
            body = resp.json()
        finally:
            if own:
                client.close()
        # Never persist secrets: cache key excludes headers, record excludes them too.
        atomic_write_json(path, {"url": url, "fetched_at": _now(), "body": body})
        return body

    def get_file(self, url: str, dest: Path, *, ttl_s: float | None = None) -> Path:
        assert_endpoint_allowed(url)
        if dest.exists() and (ttl_s is None or time.time() - dest.stat().st_mtime < ttl_s):
            return dest
        with httpx.stream("GET", url, follow_redirects=True, timeout=120) as r:
            r.raise_for_status()
            data = r.read()
        atomic_write_bytes(dest, data)
        return dest


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Manifest:
    """Tiny JSON ledger of completed steps, keyed by step id."""

    def __init__(self, path: Path):
        self.path = path
        self._data: dict = {"version": 1, "steps": {}}
        if path.exists():
            self._data = json.loads(path.read_text())

    @property
    def steps(self) -> dict:
        return self._data["steps"]

    def is_current(self, step: str, fp: str, outputs: list[Path] | None = None) -> bool:
        rec = self.steps.get(step)
        if not rec or rec.get("fingerprint") != fp:
            return False
        for p in outputs or [Path(o) for o in rec.get("outputs", {})]:
            p = Path(p)
            if not p.exists():
                return False
            want = rec.get("outputs", {}).get(str(p))
            if want and sha256_file(p) != want:
                return False
        return True

    def record(self, step: str, fp: str, outputs: list[Path], **meta: Any) -> None:
        self.steps[step] = {
            "fingerprint": fp,
            "completed_at": _now(),
            "outputs": {str(p): sha256_file(p) for p in outputs if Path(p).exists()},
            **meta,
        }
        atomic_write_json(self.path, self._data)


@contextmanager
def file_lock(path: Path) -> Iterator[None]:
    """Best-effort single-writer lock so two cron runs can't interleave."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        age = time.time() - path.stat().st_mtime
        if age < 3600:
            raise RuntimeError(f"another pitwall-ingest run holds {path} (age {age:.0f}s)")
        path.unlink(missing_ok=True)  # stale lock from a crashed run
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)
