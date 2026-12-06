"""Admin / preview dashboard (FastAPI).

Read-only: it shows data freshness, licence compliance per source and
lap-cleaning diagnostics. It never serves prediction outputs.

Auth: set ``PITWALL_ADMIN_TOKEN``; every ``/api/*`` call then needs
``Authorization: Bearer <token>``. Without a token the CLI only binds to
127.0.0.1.
"""

from __future__ import annotations

import hmac
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from pitwall_ingest import __version__, service
from pitwall_ingest.adapters import REGISTRY
from pitwall_ingest.config import Config

STATIC = Path(__file__).parent / "static"


def create_app(config: Config | None = None) -> FastAPI:
    cfg = config or Config.load()
    app = FastAPI(title="pitwall-ingest admin", version=__version__, docs_url="/api/docs", redoc_url=None)
    token = os.environ.get("PITWALL_ADMIN_TOKEN", "")

    def auth(authorization: str = Header(default="")) -> None:
        if not token:
            return
        given = authorization.removeprefix("Bearer ").strip()
        if not hmac.compare_digest(given, token):
            raise HTTPException(status_code=401, detail="admin token required")

    @app.middleware("http")
    async def headers(request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get("/healthz")
    def healthz() -> dict:
        return {"ok": True, "version": __version__}

    @app.get("/api/meta", dependencies=[Depends(auth)])
    def meta() -> dict:
        return {
            "version": __version__,
            "auth": bool(token),
            "data_dir": str(cfg.data_dir),
            "adapters": [
                {"name": n, "kind": c.kind, "description": c.description,
                 "enabled": bool(cfg["sources"].get(n, {}).get("enabled"))}
                for n, c in sorted(REGISTRY.items())
            ],
            "weather_adapter": cfg["weather"].get("adapter"),
        }

    @app.get("/api/freshness", dependencies=[Depends(auth)])
    def freshness() -> dict:
        return service.freshness(cfg)

    @app.get("/api/compliance", dependencies=[Depends(auth)])
    def compliance() -> dict:
        return service.compliance(cfg)

    @app.get("/api/diagnostics", dependencies=[Depends(auth)])
    def diagnostics(mode: str = Query("all", pattern="^(all|commercial)$")) -> list[dict]:
        return service.diagnostics_index(cfg, mode)

    @app.get("/api/diagnostics/{season}/{rnd}", dependencies=[Depends(auth)])
    def diagnostics_detail(season: int, rnd: int, session: str = "R",
                           mode: str = Query("all", pattern="^(all|commercial)$")):
        try:
            return service.diagnostics_detail(cfg, season, rnd, session, mode)
        except FileNotFoundError:
            return JSONResponse({"detail": "not found"}, status_code=404)

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
