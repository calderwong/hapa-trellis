from __future__ import annotations

import json
import os
import sys
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from .auth import BearerAuth
from .config import Settings, load_settings, write_runtime
from .engine_status import assess_trellis_engine
from .models import CommandEnvelope
from .persistence import TrellisStore
from .router import TrellisRouter
from .worker import TrellisWorker


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    write_runtime(settings)
    store = TrellisStore(settings.db_path)
    router = TrellisRouter(settings, store)
    worker = TrellisWorker(settings, store)
    worker.start()
    app.state.settings = settings
    app.state.store = store
    app.state.router = router
    app.state.worker = worker
    try:
        yield
    finally:
        worker.stop()
        store.close()


app = FastAPI(title="hapa-trellis", version="0.1.0", lifespan=lifespan)


def settings_dep() -> Settings:
    return app.state.settings


def router_dep() -> TrellisRouter:
    return app.state.router


async def auth_dep(request: Request, settings: Settings = Depends(settings_dep)) -> None:
    await BearerAuth(settings)(request)


def _is_loopback_request(request: Request) -> bool:
    client_host = request.client.host if request.client else ""
    return client_host in {"127.0.0.1", "::1", "localhost"}


@app.get("/", response_class=HTMLResponse)
def index(settings: Settings = Depends(settings_dep)) -> HTMLResponse:
    web_index = settings.project_root / "web" / "index.html"
    bootstrap = {
        "baseUrl": f"http://{settings.host}:{settings.port}",
        "token": settings.token,
        "engine": settings.engine,
        "artifactRoot": str(settings.artifact_root),
    }
    if web_index.exists():
        html = web_index.read_text(encoding="utf-8").replace(
            "__HAPA_TRELLIS_BOOTSTRAP__",
            json.dumps(bootstrap),
        )
    else:
        html = "<!doctype html><title>.hapaTrellis</title><h1>.hapaTrellis</h1>"
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


@app.get("/app.css")
def app_css(settings: Settings = Depends(settings_dep)) -> FileResponse:
    return FileResponse(settings.project_root / "web" / "app.css", media_type="text/css", headers={"Cache-Control": "no-store"})


@app.get("/app.js")
def app_js(settings: Settings = Depends(settings_dep)) -> FileResponse:
    return FileResponse(settings.project_root / "web" / "app.js", media_type="application/javascript", headers={"Cache-Control": "no-store"})


@app.get("/health")
def health(settings: Settings = Depends(settings_dep)) -> dict[str, object]:
    return {
        "ok": True,
        "service": "hapa-trellis",
        "node": ".hapaTrellis",
        "api_version": "v1",
        "runtime": {"python_version": sys.version.split()[0], "pid": os.getpid()},
        "auth": {"bearer_required": True, "local_session": "/local/session"},
        "base_url": f"http://{settings.host}:{settings.port}",
    }


@app.get("/local/session")
def local_session(request: Request, settings: Settings = Depends(settings_dep)) -> dict[str, object]:
    if not _is_loopback_request(request):
        raise HTTPException(status_code=403, detail="local session is loopback-only")
    return {
        "ok": True,
        "service": "hapa-trellis",
        "node": ".hapaTrellis",
        "api_version": "v1",
        "base_url": f"http://{settings.host}:{settings.port}",
        "token": settings.token,
        "token_path": str(settings.token_path),
        "artifact_root": str(settings.artifact_root),
    }


@app.get("/capabilities")
def capabilities(_: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    return router.capabilities()


@app.post("/v1/commands")
def commands(envelope: CommandEnvelope, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    try:
        return router.dispatch(envelope)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"not found: {exc}") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/v1/tasks")
def tasks(limit: int = 50, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    return {"ok": True, "tasks": [task.model_dump() for task in router.store.list_tasks(limit)]}


@app.get("/v1/tasks/{task_id}")
def task_get(task_id: str, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    try:
        return {"ok": True, "task": router.store.get_task(task_id).model_dump()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"task not found: {task_id}") from exc


@app.get("/v1/assets")
def assets(limit: int = 50, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    return {"ok": True, "assets": [asset.model_dump() for asset in router.store.list_assets(limit)]}


@app.get("/v1/assets/{asset_id}")
def asset_get(asset_id: str, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    try:
        return {"ok": True, "asset": router.store.get_asset(asset_id).model_dump()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"asset not found: {asset_id}") from exc


@app.get("/v1/assets/{asset_id}/download")
def asset_download(asset_id: str, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> FileResponse:
    try:
        path = router.asset_download_path(asset_id)
        return FileResponse(path)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"asset not found: {asset_id}") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/v1/events")
def events(limit: int = 100, _: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    return {"ok": True, "events": [event.model_dump() for event in router.store.list_events(limit)]}


@app.get("/v1/telemetry")
def telemetry(_: None = Depends(auth_dep), router: TrellisRouter = Depends(router_dep)) -> dict[str, object]:
    tasks = router.store.list_tasks(100)
    counts: dict[str, int] = {}
    for task in tasks:
        counts[task.status] = counts.get(task.status, 0) + 1
    return {
        "ok": True,
        "service": "hapa-trellis",
        "node": ".hapaTrellis",
        "api_version": "v1",
        "status": "online",
        "worker_running": app.state.worker.running,
        "metrics": {
            "tasks_recent": len(tasks),
            "queued": counts.get("queued", 0),
            "running": counts.get("running", 0),
            "succeeded": counts.get("succeeded", 0),
            "failed": counts.get("failed", 0),
        },
        "task_counts_recent": counts,
        "recent_tasks": [task.model_dump() for task in tasks[:12]],
    }


@app.get("/v1/engine/status")
def engine_status(_: None = Depends(auth_dep), settings: Settings = Depends(settings_dep)) -> dict[str, object]:
    return {"ok": True, "trellis_mac": assess_trellis_engine(settings.trellis_engine_dir, settings.trellis_engine_python)}
