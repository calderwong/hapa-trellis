from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse

from .auth import BrowserSessions, authorize, require_browser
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
    app.state.sessions = BrowserSessions(settings.port)
    app.state.settings = settings
    app.state.store = store
    app.state.router = router
    app.state.worker = worker
    try:
        yield
    finally:
        worker.stop()
        store.close()


app = FastAPI(title="hapa-trellis", version="0.1.0", lifespan=lifespan, docs_url=None, redoc_url=None)


def settings_dep() -> Settings:
    return app.state.settings


def router_dep() -> TrellisRouter:
    return app.state.router


async def auth_dep(request: Request, settings: Settings = Depends(settings_dep)) -> None:
    authorize(request, settings)


@app.get("/", response_class=HTMLResponse)
def index(settings: Settings = Depends(settings_dep)) -> HTMLResponse:
    return HTMLResponse((settings.project_root / "web/index.html").read_text(encoding="utf-8"), headers={
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
    })


@app.get("/v1/docs/{name}")
def guide(name: str, _: None = Depends(auth_dep), settings: Settings = Depends(settings_dep)) -> dict:
    docs = {"overview": "README.md", "interfaces": "docs/INTERFACES.md", "parity": "docs/FEATURE_PARITY.md"}
    if name not in docs:
        raise HTTPException(404, "Unknown guide")
    path = settings.project_root / docs[name]
    if not path.is_file() or path.resolve() != path or path.stat().st_size > 262144:
        raise HTTPException(404, "Guide unavailable")
    return {"source": docs[name], "body": path.read_text(encoding="utf-8")}


@app.get("/docs", include_in_schema=False)
@app.get("/redoc", include_in_schema=False)
def api_reference() -> PlainTextResponse:
    return PlainTextResponse("Trellis API v1 · /openapi.json\nOpen / for Operator guides and interface coverage.")


@app.get("/app.css")
def app_css(settings: Settings = Depends(settings_dep)) -> FileResponse:
    return FileResponse(settings.project_root / "web" / "app.css", media_type="text/css", headers={"Cache-Control": "no-store"})


@app.get("/session.js")
def browser_client(settings: Settings = Depends(settings_dep)) -> FileResponse:
    return FileResponse(settings.project_root / "web/session.js", media_type="application/javascript", headers={"Cache-Control": "no-store"})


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
        "auth": {"bearer_required": True, "local_session": "/local/session", "session_method": "POST" if getattr(app.state, "listener", None) else None},
        "base_url": settings.base_url,
    }


@app.post("/local/session")
async def local_session(request: Request, response: Response, settings: Settings = Depends(settings_dep)) -> dict:
    require_browser(request, settings)
    if request.url.query or "authorization" in request.headers or "transfer-encoding" in request.headers:
        raise HTTPException(400, "Empty session request required")
    async for chunk in request.stream():
        if chunk:
            raise HTTPException(400, "Empty session request required")
    request.app.state.sessions.issue(request, response)
    return {"ok": True, "node": ".hapaTrellis"}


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
