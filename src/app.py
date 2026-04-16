import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from src.infrastructure.config import settings
from src.infrastructure.database import create_db_engine, get_session_factory
from src.api.dependencies import get_engine, get_session_factory_instance
from src.api.routes import resumes, jobs, greetings, settings as settings_routes, dashboard, auth, greeting_queue

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_db_engine(settings.db_url)
    app.state.engine = engine
    app.state.session_factory = get_session_factory(engine)
    from src.services.settings_service import SettingsService
    from sqlalchemy.orm import Session
    session = app.state.session_factory()
    try:
        settings_svc = SettingsService(session)
        settings_svc.init_defaults()
        logger.info("Database initialized and default settings created.")
    finally:
        session.close()
    yield


app = FastAPI(title="JobFilter API", version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def cors_middleware(request: Request, call_next):
    if request.method == "OPTIONS":
        response = JSONResponse(content={"status": "ok"})
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "*"
        return response
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


app.include_router(resumes.router)
app.include_router(jobs.router)
app.include_router(greetings.router)
app.include_router(settings_routes.router)
app.include_router(dashboard.router)
app.include_router(auth.router)
app.include_router(greeting_queue.router)

web_ui_dist = Path(__file__).parent.parent / "web-ui" / "dist"
if web_ui_dist.exists():
    app.mount("/assets", StaticFiles(directory=str(web_ui_dist / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("auth/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Not found")
        index_file = web_ui_dist / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return {"message": "JobFilter API is running. Build the frontend with 'npm run build' in web-ui/."}


def run_server():
    import uvicorn
    import sys
    logger.info(f"Starting server on port {settings.server_port}")
    try:
        uvicorn.run("src.app:app", host="0.0.0.0", port=settings.server_port, reload=False)
    except Exception as e:
        logger.error(f"Server error: {e}")
        print(f"ERROR: {e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    run_server()
