import logging
import shutil
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from src.infrastructure.config import settings
from src.infrastructure.auth_db import create_auth_engine, get_auth_session_factory, User
from src.infrastructure.database import get_user_engine, init_business_db
from src.api.middleware import TenantMiddleware
from src.api.routes import resumes, jobs, greetings, settings as settings_routes, dashboard, auth, greeting_queue
from src.api.routes import admin

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def _migrate_existing_db():
    old_db = Path(settings.data_dir) / "jobfilter.db"
    if not old_db.exists():
        return
    session_factory = get_auth_session_factory(create_auth_engine())
    session = session_factory()
    try:
        admin_exists = session.query(User).filter(User.role == "admin").first()
        if admin_exists:
            return
        from src.services.user_service import hash_password
        admin_user = User(
            username=settings.web_username,
            password_hash=hash_password(settings.web_password),
            display_name="管理员",
            role="admin",
            is_active=True,
            must_change_password=True,
        )
        session.add(admin_user)
        session.commit()
        session.refresh(admin_user)

        target = Path(settings.data_dir) / f"user_{admin_user.id}.db"
        shutil.copy2(str(old_db), str(target))
        logger.info(f"Migrated existing jobfilter.db to user_{admin_user.id}.db for admin '{admin_user.username}'")
    except Exception as e:
        session.rollback()
        logger.error(f"Migration failed, original DB untouched: {e}")
    finally:
        session.close()


def _ensure_admin():
    session_factory = get_auth_session_factory(create_auth_engine())
    session = session_factory()
    try:
        admin_exists = session.query(User).filter(User.role == "admin").first()
        if not admin_exists:
            from src.services.user_service import hash_password
            admin_user = User(
                username=settings.web_username,
                password_hash=hash_password(settings.web_password),
                display_name="管理员",
                role="admin",
                is_active=True,
                must_change_password=True,
            )
            session.add(admin_user)
            session.commit()
            logger.info(f"Created admin user: {admin_user.username}")
    finally:
        session.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    _migrate_existing_db()
    _ensure_admin()
    yield


app = FastAPI(title="JobFilter API", version="2.0.0", lifespan=lifespan)
app.add_middleware(TenantMiddleware)


@app.middleware("http")
async def cors_middleware(request: Request, call_next):
    if request.method == "OPTIONS":
        response = JSONResponse(content={"status": "ok"})
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "*"
        response.headers["Access-Control-Allow-Credentials"] = "true"
        return response
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response


app.include_router(resumes.router)
app.include_router(jobs.router)
app.include_router(greetings.router)
app.include_router(settings_routes.router)
app.include_router(dashboard.router)
app.include_router(auth.router)
app.include_router(greeting_queue.router)
app.include_router(admin.router)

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
