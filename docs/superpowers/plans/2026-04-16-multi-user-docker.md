# 多用户注册 + Docker 部署 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将单用户系统改造为多用户平台（管理员创建账号、每用户独立SQLite、JWT认证、Docker单容器部署）

**Architecture:** 全局 users.db 存用户认证信息，每用户 data/user_{id}.db 存业务数据。JWT Bearer Token 认证，TenantMiddleware 按用户路由数据库连接。单 Docker 容器打包前端+后端。

**Tech Stack:** FastAPI, SQLAlchemy, PyJWT, passlib/bcrypt, Vue 3, Docker

---

## 文件变更清单

### 新建文件
| 文件 | 职责 |
|------|------|
| `src/infrastructure/auth_db.py` | 用户认证数据库（User模型 + 引擎创建） |
| `src/services/user_service.py` | 用户CRUD + 密码哈希 + JWT生成/验证 |
| `src/api/routes/admin.py` | 管理员用户管理API |
| `src/api/middleware.py` | TenantMiddleware（JWT解析 + 用户路由） |
| `web-ui/src/api/auth.ts` | 前端认证API |
| `web-ui/src/api/admin.ts` | 前端管理员API |
| `web-ui/src/composables/useAuth.ts` | 认证状态管理 |
| `web-ui/src/views/UserManagementView.vue` | 用户管理页面 |
| `web-ui/src/views/ChangePasswordView.vue` | 修改密码页面 |
| `Dockerfile` | Docker镜像构建 |
| `docker-compose.yml` | Docker部署配置 |
| `.dockerignore` | Docker忽略文件 |

### 修改文件
| 文件 | 改动 |
|------|------|
| `src/infrastructure/database.py` | 新增 `get_user_engine()` 引擎池函数 |
| `src/infrastructure/config.py` | 新增 `SECRET_KEY`, `DATA_DIR`, `TOKEN_EXPIRE_DAYS` 配置 |
| `src/api/dependencies.py` | `get_db()` 改为按用户路由；移除全局 engine |
| `src/api/routes/auth.py` | 重写为JWT认证（login/logout/status/password） |
| `src/app.py` | 注册 TenantMiddleware + admin router；启动时初始化 auth DB + 自动迁移 |
| `src/api/routes/greeting_queue.py` | runGreetingLoop 的 pending/report 请求需带 auth token（背景说明） |
| `chrome-extension/background.js` | runGreetingLoop 的 fetch 请求加 Authorization header |
| `requirements.txt` | 新增 PyJWT, bcrypt, passlib |
| `.env.example` | 新增 SECRET_KEY, DATA_DIR, TOKEN_EXPIRE_DAYS |
| `web-ui/src/router/index.ts` | 新增路由：/admin/users, /change-password；守卫检查 must_change_password |
| `web-ui/src/views/LoginView.vue` | 登录后存储JWT token + 用户信息 |
| `web-ui/src/components/Header.vue` | 显示用户名+退出；管理员显示"用户管理"入口 |
| `web-ui/src/components/Sidebar.vue` | 管理员角色显示"用户管理"菜单项 |
| `web-ui/src/App.vue` | 不变（路由守卫在router中处理） |

---

## Task 1: 后端认证基础设施

**Files:**
- Create: `src/infrastructure/auth_db.py`
- Modify: `src/infrastructure/config.py`
- Modify: `requirements.txt`
- Modify: `.env.example`

- [ ] **Step 1: 更新 requirements.txt**

在 `requirements.txt` 末尾追加：
```
PyJWT==2.8.0
bcrypt==4.1.2
passlib==1.7.4
```

- [ ] **Step 2: 更新 .env.example**

替换为：
```
SERVER_PORT=8000
DATA_DIR=./data
DB_URL=sqlite:///./data/users.db
SECRET_KEY=your-secret-key-change-me
WEB_USERNAME=admin
WEB_PASSWORD=admin123
TOKEN_EXPIRE_DAYS=7
CORS_ORIGINS=["http://localhost:5173"]
```

- [ ] **Step 3: 更新 config.py**

`src/infrastructure/config.py` 替换为：
```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    server_port: int = 8000
    data_dir: str = "./data"
    db_url: str = "sqlite:///./data/users.db"
    secret_key: str = "change-me-in-production"
    web_username: str = "admin"
    web_password: str = "admin123"
    token_expire_days: int = 7
    cors_origins: list[str] = ["*"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

- [ ] **Step 4: 创建 auth_db.py**

`src/infrastructure/auth_db.py`：
```python
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Column, Integer, String, Boolean, DateTime, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from src.infrastructure.config import settings

AuthBase = declarative_base()


class User(AuthBase):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    display_name = Column(String(100), default="")
    role = Column(String(20), default="user")
    is_active = Column(Boolean, default=True)
    must_change_password = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )


def create_auth_engine():
    db_url = settings.db_url
    if db_url.startswith("sqlite:///"):
        db_path = db_url.replace("sqlite:///", "", 1)
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(db_url, echo=False)
    AuthBase.metadata.create_all(engine)
    return engine


def get_auth_session_factory(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)
```

- [ ] **Step 5: 安装依赖并验证**

Run: `pip install PyJWT bcrypt passlib`
Expected: 安装成功

- [ ] **Step 6: Commit**

```
feat: add auth database model and config for multi-user
```

---

## Task 2: 用户服务（CRUD + JWT + 密码）

**Files:**
- Create: `src/services/user_service.py`

- [ ] **Step 1: 创建 user_service.py**

```python
from datetime import datetime, timezone, timedelta
from typing import Optional

import jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from src.infrastructure.auth_db import User
from src.infrastructure.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.token_expire_days)
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def get_by_username(self, username: str) -> Optional[User]:
        return self.db.query(User).filter(User.username == username).first()

    def get_by_id(self, user_id: int) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id).first()

    def list_users(self):
        return self.db.query(User).order_by(User.id).all()

    def create_user(self, username: str, password: str, display_name: str = "", role: str = "user") -> User:
        user = User(
            username=username,
            password_hash=hash_password(password),
            display_name=display_name or username,
            role=role,
            is_active=True,
            must_change_password=False,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        from src.infrastructure.database import get_user_engine, init_business_db
        engine = get_user_engine(user.id)
        init_business_db(engine)

        return user

    def update_user(self, user_id: int, **kwargs) -> Optional[User]:
        user = self.get_by_id(user_id)
        if not user:
            return None
        if "password" in kwargs:
            user.password_hash = hash_password(kwargs.pop("password"))
        for k, v in kwargs.items():
            if hasattr(user, k):
                setattr(user, k, v)
        user.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete_user(self, user_id: int) -> bool:
        user = self.get_by_id(user_id)
        if not user:
            return False
        user.is_active = False
        user.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.commit()
        return True

    def authenticate(self, username: str, password: str) -> Optional[User]:
        user = self.get_by_username(username)
        if not user or not user.is_active:
            return None
        if verify_password(password, user.password_hash):
            return user
        return None

    def login(self, username: str, password: str) -> Optional[dict]:
        user = self.authenticate(username, password)
        if not user:
            return None
        token = create_access_token({
            "sub": user.id,
            "username": user.username,
            "role": user.role,
        })
        return {
            "token": token,
            "user": {
                "id": user.id,
                "username": user.username,
                "display_name": user.display_name,
                "role": user.role,
                "must_change_password": user.must_change_password,
            },
        }

    def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        user = self.get_by_id(user_id)
        if not user:
            return False
        if not verify_password(old_password, user.password_hash):
            return False
        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        user.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.commit()
        return True
```

- [ ] **Step 2: Commit**

```
feat: add user service with JWT auth, password hashing, CRUD
```

---

## Task 3: 数据库路由（引擎池 + 业务库初始化）

**Files:**
- Modify: `src/infrastructure/database.py`

- [ ] **Step 1: 在 database.py 末尾追加引擎池函数**

在文件末尾追加（不改动现有代码）：
```python
from src.infrastructure.config import settings as _cfg

_engine_pool: dict = {}


def get_user_engine(user_id: int):
    if user_id not in _engine_pool:
        db_path = Path(_cfg.data_dir) / f"user_{user_id}.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        _engine_pool[user_id] = engine
    return _engine_pool[user_id]


def init_business_db(engine):
    Base.metadata.create_all(engine)
    from sqlalchemy.orm import Session as SaSession
    session = sessionmaker(bind=engine)()
    try:
        from src.services.settings_service import SettingsService
        svc = SettingsService(session)
        svc.init_defaults()
    finally:
        session.close()
```

- [ ] **Step 2: Commit**

```
feat: add per-user engine pool and business DB initialization
```

---

## Task 4: TenantMiddleware + 依赖注入改造

**Files:**
- Create: `src/api/middleware.py`
- Modify: `src/api/dependencies.py`

- [ ] **Step 1: 创建 middleware.py**

```python
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from src.services.user_service import decode_access_token

EXCLUDED_PATHS = [
    "/api/auth/login",
    "/api/auth/status",
    "/assets/",
    "/favicon.ico",
]


class TenantMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        for excluded in EXCLUDED_PATHS:
            if path.startswith(excluded) or path == excluded:
                request.state.user_id = None
                request.state.user_role = None
                request.state.username = None
                return await call_next(request)

        if path.startswith("/api/") or path.startswith("/auth/"):
            token = None
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
            if not token:
                token = request.cookies.get("auth_token")

            if not token:
                raise HTTPException(status_code=401, detail="未登录")

            payload = decode_access_token(token)
            if not payload:
                raise HTTPException(status_code=401, detail="登录已过期")

            request.state.user_id = payload.get("sub")
            request.state.user_role = payload.get("role")
            request.state.username = payload.get("username")

            if not request.state.user_id:
                raise HTTPException(status_code=401, detail="无效的认证信息")

        else:
            request.state.user_id = None
            request.state.user_role = None
            request.state.username = None

        return await call_next(request)
```

- [ ] **Step 2: 改造 dependencies.py**

替换 `src/api/dependencies.py` 为：
```python
from typing import Generator
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from src.infrastructure.database import get_user_engine
from src.services.scoring_service import score_resume, check_mandatory_filters
from src.services.resume_service import ResumeService
from src.services.job_service import JobService
from src.services.greeting_service import GreetingService
from src.services.settings_service import SettingsService
from src.services.dashboard_service import DashboardService
from src.services.export_service import export_resumes_to_excel, export_greetings_to_excel
from src.services.greeting_queue_service import GreetingQueueService
from src.infrastructure.database import get_session_factory as _get_sf


def get_db(request: Request) -> Generator[Session, None, None]:
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise ValueError("No user_id in request state")
    engine = get_user_engine(user_id)
    factory = _get_sf(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()


def get_scoring_service():
    return {"score_resume": score_resume, "check_mandatory_filters": check_mandatory_filters}


def get_resume_service(db: Session = Depends(get_db)) -> ResumeService:
    return ResumeService(db)


def get_job_service(db: Session = Depends(get_db)) -> JobService:
    return JobService(db)


def get_greeting_service(db: Session = Depends(get_db)) -> GreetingService:
    return GreetingService(db)


def get_settings_service(db: Session = Depends(get_db)) -> SettingsService:
    return SettingsService(db)


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


def get_greeting_queue_service(db: Session = Depends(get_db)) -> GreetingQueueService:
    return GreetingQueueService(db)


def get_export_service():
    return {"export_resumes": export_resumes_to_excel, "export_greetings": export_greetings_to_excel}
```

- [ ] **Step 3: Commit**

```
feat: add TenantMiddleware and refactor dependencies for per-user DB routing
```

---

## Task 5: 重写认证路由 + 管理员路由

**Files:**
- Modify: `src/api/routes/auth.py`
- Create: `src/api/routes/admin.py`

- [ ] **Step 1: 重写 auth.py**

替换 `src/api/routes/auth.py`：
```python
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from src.infrastructure.auth_db import create_auth_engine, get_auth_session_factory
from src.services.user_service import UserService

router = APIRouter(prefix="/api/auth", tags=["auth"])

_auth_engine = None
_auth_session_factory = None


def _get_auth_session():
    global _auth_engine, _auth_session_factory
    if _auth_engine is None:
        _auth_engine = create_auth_engine()
        _auth_session_factory = get_auth_session_factory(_auth_engine)
    return _auth_session_factory()


@router.post("/login")
def login(credentials: dict, response: Response):
    username = credentials.get("username", "")
    password = credentials.get("password", "")
    session = _get_auth_session()
    try:
        svc = UserService(session)
        result = svc.login(username, password)
        if not result:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        resp = JSONResponse(content={"code": 0, "message": "success", "data": result})
        resp.set_cookie(
            key="auth_token",
            value=result["token"],
            httponly=True,
            samesite="lax",
            max_age=60 * 60 * 24 * 7,
            path="/",
        )
        return resp
    finally:
        session.close()


@router.post("/logout")
def logout():
    resp = JSONResponse(content={"code": 0, "message": "success"})
    resp.delete_cookie(key="auth_token", path="/")
    return resp


@router.get("/status")
def status(request: Request):
    user_id = getattr(request.state, "user_id", None)
    username = getattr(request.state, "username", None)
    role = getattr(request.state, "user_role", None)
    if user_id:
        return {"code": 0, "message": "success", "data": {"authenticated": True, "username": username, "role": role}}
    return {"code": 0, "message": "success", "data": {"authenticated": False}}


@router.put("/password")
def change_password(request: Request, body: dict):
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    old_password = body.get("old_password", "")
    new_password = body.get("new_password", "")
    if not old_password or not new_password:
        raise HTTPException(status_code=400, detail="请输入旧密码和新密码")
    if len(new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码至少6位")
    session = _get_auth_session()
    try:
        svc = UserService(session)
        ok = svc.change_password(int(user_id), old_password, new_password)
        if not ok:
            raise HTTPException(status_code=400, detail="旧密码不正确")
        return {"code": 0, "message": "密码修改成功"}
    finally:
        session.close()
```

- [ ] **Step 2: 创建 admin.py**

`src/api/routes/admin.py`：
```python
from fastapi import APIRouter, HTTPException, Request

from src.infrastructure.auth_db import create_auth_engine, get_auth_session_factory
from src.services.user_service import UserService

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _get_auth_session():
    engine = create_auth_engine()
    factory = get_auth_session_factory(engine)
    return factory()


def _require_admin(request: Request):
    role = getattr(request.state, "user_role", None)
    if role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")


@router.get("/users")
def list_users(request: Request):
    _require_admin(request)
    session = _get_auth_session()
    try:
        svc = UserService(session)
        users = svc.list_users()
        return {
            "code": 0,
            "data": [
                {
                    "id": u.id,
                    "username": u.username,
                    "display_name": u.display_name,
                    "role": u.role,
                    "is_active": u.is_active,
                    "must_change_password": u.must_change_password,
                    "created_at": u.created_at.isoformat() if u.created_at else None,
                }
                for u in users
            ],
        }
    finally:
        session.close()


@router.post("/users")
def create_user(request: Request, body: dict):
    _require_admin(request)
    username = body.get("username", "").strip()
    password = body.get("password", "")
    display_name = body.get("display_name", "").strip()
    role = body.get("role", "user")

    if not username or not password:
        raise HTTPException(status_code=400, detail="用户名和密码不能为空")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="密码至少6位")
    if role not in ("admin", "user"):
        role = "user"

    session = _get_auth_session()
    try:
        svc = UserService(session)
        existing = svc.get_by_username(username)
        if existing:
            raise HTTPException(status_code=400, detail="用户名已存在")
        user = svc.create_user(username, password, display_name, role)
        return {
            "code": 0,
            "message": "创建成功",
            "data": {
                "id": user.id,
                "username": user.username,
                "display_name": user.display_name,
                "role": user.role,
            },
        }
    finally:
        session.close()


@router.put("/users/{user_id}")
def update_user(request: Request, user_id: int, body: dict):
    _require_admin(request)
    current_user_id = getattr(request.state, "user_id", None)
    if str(current_user_id) == str(user_id) and "is_active" in body and not body["is_active"]:
        raise HTTPException(status_code=400, detail="不能禁用自己的账号")

    session = _get_auth_session()
    try:
        svc = UserService(session)
        user = svc.update_user(user_id, **body)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {
            "code": 0,
            "message": "更新成功",
            "data": {
                "id": user.id,
                "username": user.username,
                "display_name": user.display_name,
                "role": user.role,
                "is_active": user.is_active,
            },
        }
    finally:
        session.close()


@router.delete("/users/{user_id}")
def delete_user(request: Request, user_id: int):
    _require_admin(request)
    current_user_id = getattr(request.state, "user_id", None)
    if str(current_user_id) == str(user_id):
        raise HTTPException(status_code=400, detail="不能删除自己的账号")

    session = _get_auth_session()
    try:
        svc = UserService(session)
        ok = svc.delete_user(user_id)
        if not ok:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {"code": 0, "message": "用户已禁用"}
    finally:
        session.close()


@router.put("/users/{user_id}/reset-password")
def reset_password(request: Request, user_id: int, body: dict):
    _require_admin(request)
    new_password = body.get("new_password", "")
    if not new_password or len(new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码至少6位")

    session = _get_auth_session()
    try:
        svc = UserService(session)
        user = svc.update_user(user_id, password=new_password, must_change_password=True)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {"code": 0, "message": "密码已重置"}
    finally:
        session.close()
```

- [ ] **Step 3: Commit**

```
feat: rewrite auth routes with JWT and add admin user management API
```

---

## Task 6: 改造 app.py（启动逻辑 + 中间件注册）

**Files:**
- Modify: `src/app.py`

- [ ] **Step 1: 替换 app.py**

```python
import os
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
        from src.services.user_service import UserService, hash_password
        admin = User(
            username=settings.web_username,
            password_hash=hash_password(settings.web_password),
            display_name="管理员",
            role="admin",
            is_active=True,
            must_change_password=True,
        )
        session.add(admin)
        session.commit()
        session.refresh(admin)

        target = Path(settings.data_dir) / f"user_{admin.id}.db"
        shutil.copy2(str(old_db), str(target))
        logger.info(f"Migrated existing jobfilter.db to user_{admin.id}.db for admin '{admin.username}'")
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
            admin = User(
                username=settings.web_username,
                password_hash=hash_password(settings.web_password),
                display_name="管理员",
                role="admin",
                is_active=True,
                must_change_password=True,
            )
            session.add(admin)
            session.commit()
            logger.info(f"Created admin user: {admin.username}")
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
```

- [ ] **Step 2: 验证后端启动**

Run: `python -c "from src.app import app; print('OK')"`
Expected: OK

- [ ] **Step 3: Commit**

```
feat: integrate auth DB, migration, middleware into app startup
```

---

## Task 7: 前端认证API + composable

**Files:**
- Create: `web-ui/src/api/auth.ts`
- Create: `web-ui/src/api/admin.ts`
- Create: `web-ui/src/composables/useAuth.ts`

- [ ] **Step 1: 创建 auth.ts**

```typescript
import { http } from '../lib/http'

export function login(username: string, password: string) {
  return http.post<{ code: number; message: string; data: {
    token: string
    user: { id: number; username: string; display_name: string; role: string; must_change_password: boolean }
  } }>('/api/auth/login', { username, password })
}

export function logout() {
  return http.post('/api/auth/logout')
}

export function getAuthStatus() {
  return http.get<{ code: number; data: { authenticated: boolean; username?: string; role?: string } }>('/api/auth/status')
}

export function changePassword(old_password: string, new_password: string) {
  return http.put('/api/auth/password', { old_password, new_password })
}
```

- [ ] **Step 2: 创建 admin.ts**

```typescript
import { http } from '../lib/http'

export interface AdminUser {
  id: number
  username: string
  display_name: string
  role: string
  is_active: boolean
  must_change_password: boolean
  created_at: string | null
}

export function listUsers() {
  return http.get<{ code: number; data: AdminUser[] }>('/api/admin/users')
}

export function createUser(data: { username: string; password: string; display_name?: string; role?: string }) {
  return http.post<{ code: number; message: string; data: AdminUser }>('/api/admin/users', data)
}

export function updateUser(id: number, data: Record<string, unknown>) {
  return http.put<{ code: number; message: string }>(`/api/admin/users/${id}`, data)
}

export function deleteUser(id: number) {
  return http.delete<{ code: number; message: string }>(`/api/admin/users/${id}`)
}

export function resetPassword(id: number, new_password: string) {
  return http.put<{ code: number; message: string }>(`/api/admin/users/${id}/reset-password`, { new_password })
}
```

- [ ] **Step 3: 创建 useAuth.ts**

```typescript
import { ref, computed } from 'vue'

const userInfo = ref<{
  id: number
  username: string
  display_name: string
  role: string
  must_change_password: boolean
} | null>(null)

export function useAuth() {
  function loadFromStorage() {
    const raw = localStorage.getItem('user_info')
    if (raw) {
      try { userInfo.value = JSON.parse(raw) } catch { userInfo.value = null }
    }
    const token = localStorage.getItem('token')
    if (token && !userInfo.value) {
      try {
        const parts = token.split('.')
        if (parts.length === 3) {
          const payload = JSON.parse(atob(parts[1]))
          userInfo.value = {
            id: payload.sub,
            username: payload.username,
            display_name: payload.username,
            role: payload.role,
            must_change_password: false,
          }
        }
      } catch { /* ignore */ }
    }
  }

  function setUser(data: { id: number; username: string; display_name: string; role: string; must_change_password: boolean }) {
    userInfo.value = data
    localStorage.setItem('user_info', JSON.stringify(data))
  }

  function clearUser() {
    userInfo.value = null
    localStorage.removeItem('user_info')
    localStorage.removeItem('token')
    localStorage.removeItem('username')
  }

  const isLoggedIn = computed(() => !!userInfo.value)
  const isAdmin = computed(() => userInfo.value?.role === 'admin')
  const mustChangePassword = computed(() => userInfo.value?.must_change_password === true)

  loadFromStorage()

  return { userInfo, isLoggedIn, isAdmin, mustChangePassword, setUser, clearUser, loadFromStorage }
}
```

- [ ] **Step 4: Commit**

```
feat: add frontend auth API, admin API, useAuth composable
```

---

## Task 8: 前端页面（登录改造 + 用户管理 + 修改密码）

**Files:**
- Modify: `web-ui/src/views/LoginView.vue`
- Create: `web-ui/src/views/UserManagementView.vue`
- Create: `web-ui/src/views/ChangePasswordView.vue`
- Modify: `web-ui/src/router/index.ts`
- Modify: `web-ui/src/components/Header.vue`
- Modify: `web-ui/src/components/Sidebar.vue`

- [ ] **Step 1: 更新 LoginView.vue**

`<script setup>` 部分的 `handleLogin` 函数替换为：
```typescript
async function handleLogin() {
  loading.value = true
  error.value = ''
  try {
    const data = await http.post<any>('/api/auth/login', {
      username: username.value,
      password: password.value,
    })
    const result = data.data || data
    localStorage.setItem('token', result.token)
    localStorage.setItem('username', result.user.username)

    const { setUser } = useAuth()
    setUser(result.user)

    if (result.user.must_change_password) {
      router.push('/change-password')
    } else {
      router.push('/dashboard')
    }
  } catch (e: any) {
    error.value = e.message || '登录失败，请检查用户名和密码'
  } finally {
    loading.value = false
  }
}
```

同时在 `<script setup>` 中添加 import：
```typescript
import { useAuth } from '../composables/useAuth'
```

- [ ] **Step 2: 创建 ChangePasswordView.vue**

```vue
<template>
  <div class="min-h-screen bg-gray-100 flex items-center justify-center p-4">
    <div class="bg-white rounded-xl shadow-lg p-8 w-full max-w-md">
      <h1 class="text-2xl font-bold text-gray-800 text-center mb-2">修改密码</h1>
      <p v-if="forced" class="text-sm text-orange-600 text-center mb-6">首次登录请修改默认密码</p>
      <p v-else class="text-sm text-gray-500 text-center mb-6">请输入新密码</p>

      <form @submit.prevent="handleSubmit" class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">旧密码</label>
          <input v-model="oldPassword" type="password" required class="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none" />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">新密码</label>
          <input v-model="newPassword" type="password" required minlength="6" class="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none" />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">确认新密码</label>
          <input v-model="confirmPassword" type="password" required class="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none" />
        </div>
        <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">{{ error }}</div>
        <button type="submit" :disabled="loading" class="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-2.5 rounded-lg transition-colors disabled:opacity-50">
          {{ loading ? '提交中...' : '确认修改' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { changePassword } from '../api/auth'
import { useAuth } from '../composables/useAuth'
import { useToast } from '../composables/toast'

const router = useRouter()
const route = useRoute()
const toast = useToast()
const forced = route.query.forced === '1'

const oldPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const error = ref('')

async function handleSubmit() {
  error.value = ''
  if (newPassword.value !== confirmPassword.value) {
    error.value = '两次输入的密码不一致'
    return
  }
  if (newPassword.value.length < 6) {
    error.value = '新密码至少6位'
    return
  }
  loading.value = true
  try {
    await changePassword(oldPassword.value, newPassword.value)
    const { setUser, userInfo } = useAuth()
    if (userInfo.value) {
      setUser({ ...userInfo.value, must_change_password: false })
    }
    toast.show('密码修改成功', 'success')
    router.push('/dashboard')
  } catch (e: any) {
    error.value = e.message || '修改失败'
  } finally {
    loading.value = false
  }
}
</script>
```

- [ ] **Step 3: 创建 UserManagementView.vue**

```vue
<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">用户管理</h2>
      <button @click="openCreate" class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700">添加用户</button>
    </div>

    <div class="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-gray-50 text-gray-600">
          <tr>
            <th class="px-4 py-3 text-left">ID</th>
            <th class="px-4 py-3 text-left">用户名</th>
            <th class="px-4 py-3 text-left">显示名</th>
            <th class="px-4 py-3 text-left">角色</th>
            <th class="px-4 py-3 text-left">状态</th>
            <th class="px-4 py-3 text-left">创建时间</th>
            <th class="px-4 py-3 text-right">操作</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-100">
          <tr v-for="u in users" :key="u.id" class="hover:bg-gray-50">
            <td class="px-4 py-3">{{ u.id }}</td>
            <td class="px-4 py-3 font-medium">{{ u.username }}</td>
            <td class="px-4 py-3">{{ u.display_name || '-' }}</td>
            <td class="px-4 py-3">
              <span :class="u.role === 'admin' ? 'bg-purple-100 text-purple-700' : 'bg-gray-100 text-gray-600'" class="px-2 py-0.5 rounded text-xs">{{ u.role === 'admin' ? '管理员' : '用户' }}</span>
            </td>
            <td class="px-4 py-3">
              <span :class="u.is_active ? 'text-green-600' : 'text-red-500'">{{ u.is_active ? '启用' : '禁用' }}</span>
            </td>
            <td class="px-4 py-3 text-gray-500">{{ u.created_at?.slice(0, 10) || '-' }}</td>
            <td class="px-4 py-3 text-right space-x-2">
              <button @click="toggleActive(u)" :class="u.is_active ? 'text-orange-600 hover:text-orange-700' : 'text-green-600 hover:text-green-700'" class="text-xs">{{ u.is_active ? '禁用' : '启用' }}</button>
              <button @click="openResetPassword(u)" class="text-xs text-blue-600 hover:text-blue-700">重置密码</button>
              <button @click="handleDelete(u)" class="text-xs text-red-600 hover:text-red-700">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="showModal" class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center" @click.self="showModal = false">
      <div class="bg-white rounded-xl shadow-xl p-6 w-full max-w-md">
        <h3 class="text-lg font-semibold mb-4">{{ isCreate ? '添加用户' : '重置密码' }}</h3>

        <template v-if="isCreate">
          <div class="space-y-3">
            <div>
              <label class="block text-sm text-gray-600 mb-1">用户名</label>
              <input v-model="form.username" class="w-full px-3 py-2 border rounded-lg text-sm" />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">密码</label>
              <input v-model="form.password" type="password" class="w-full px-3 py-2 border rounded-lg text-sm" placeholder="至少6位" />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">显示名</label>
              <input v-model="form.display_name" class="w-full px-3 py-2 border rounded-lg text-sm" />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">角色</label>
              <select v-model="form.role" class="w-full px-3 py-2 border rounded-lg text-sm">
                <option value="user">普通用户</option>
                <option value="admin">管理员</option>
              </select>
            </div>
          </div>
        </template>

        <template v-else>
          <p class="text-sm text-gray-600 mb-3">为用户 <strong>{{ editTarget?.username }}</strong> 设置新密码：</p>
          <input v-model="form.password" type="password" class="w-full px-3 py-2 border rounded-lg text-sm" placeholder="至少6位" />
        </template>

        <div v-if="modalError" class="mt-2 text-sm text-red-600">{{ modalError }}</div>

        <div class="flex justify-end gap-3 mt-5">
          <button @click="showModal = false" class="px-4 py-2 text-sm border rounded-lg hover:bg-gray-50">取消</button>
          <button @click="handleModalSubmit" :disabled="modalLoading" class="px-4 py-2 text-sm bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50">
            {{ modalLoading ? '处理中...' : '确认' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { listUsers, createUser, updateUser, deleteUser, resetPassword, type AdminUser } from '../api/admin'
import { useToast } from '../composables/toast'

const toast = useToast()
const users = ref<AdminUser[]>([])
const showModal = ref(false)
const isCreate = ref(true)
const editTarget = ref<AdminUser | null>(null)
const modalError = ref('')
const modalLoading = ref(false)

const form = ref({ username: '', password: '', display_name: '', role: 'user' })

async function load() {
  try {
    const res = await listUsers()
    users.value = (res as any).data || res
  } catch (e: any) {
    toast.show(e.message || '加载失败', 'error')
  }
}

function openCreate() {
  isCreate.value = true
  editTarget.value = null
  form.value = { username: '', password: '', display_name: '', role: 'user' }
  modalError.value = ''
  showModal.value = true
}

function openResetPassword(u: AdminUser) {
  isCreate.value = false
  editTarget.value = u
  form.value.password = ''
  modalError.value = ''
  showModal.value = true
}

async function handleModalSubmit() {
  modalError.value = ''
  if (isCreate.value) {
    if (!form.value.username || !form.value.password) {
      modalError.value = '用户名和密码不能为空'
      return
    }
    if (form.value.password.length < 6) {
      modalError.value = '密码至少6位'
      return
    }
  } else {
    if (!form.value.password || form.value.password.length < 6) {
      modalError.value = '新密码至少6位'
      return
    }
  }
  modalLoading.value = true
  try {
    if (isCreate.value) {
      await createUser(form.value)
      toast.show('用户创建成功', 'success')
    } else if (editTarget.value) {
      await resetPassword(editTarget.value.id, form.value.password)
      toast.show('密码已重置', 'success')
    }
    showModal.value = false
    await load()
  } catch (e: any) {
    modalError.value = e.message || '操作失败'
  } finally {
    modalLoading.value = false
  }
}

async function toggleActive(u: AdminUser) {
  try {
    await updateUser(u.id, { is_active: !u.is_active })
    toast.show(u.is_active ? '已禁用' : '已启用', 'success')
    await load()
  } catch (e: any) {
    toast.show(e.message || '操作失败', 'error')
  }
}

async function handleDelete(u: AdminUser) {
  if (!confirm(`确定要删除用户 ${u.username} 吗？`)) return
  try {
    await deleteUser(u.id)
    toast.show('已删除', 'success')
    await load()
  } catch (e: any) {
    toast.show(e.message || '删除失败', 'error')
  }
}

onMounted(load)
</script>
```

> 注意：`confirm` 在实际使用中需要替换为 Toast 确认，但此处为 MVP 阶段简化。

- [ ] **Step 4: 更新路由 router/index.ts**

替换 `web-ui/src/router/index.ts`：
```typescript
import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: () => import('../views/LoginView.vue') },
    { path: '/change-password', name: 'change-password', component: () => import('../views/ChangePasswordView.vue') },
    { path: '/', redirect: '/dashboard' },
    { path: '/dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue') },
    { path: '/resumes', name: 'resumes', component: () => import('../views/ResumesView.vue') },
    { path: '/jobs', name: 'jobs', component: () => import('../views/JobsView.vue') },
    { path: '/greetings', name: 'greetings', component: () => import('../views/GreetingsView.vue') },
    { path: '/settings', name: 'settings', component: () => import('../views/SettingsView.vue') },
    { path: '/settings/scoring', name: 'scoring-settings', component: () => import('../views/ScoringSettingsView.vue') },
    { path: '/admin/users', name: 'admin-users', component: () => import('../views/UserManagementView.vue') },
  ],
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  if (to.name !== 'login' && to.name !== 'change-password' && !token) {
    return { name: 'login' }
  }
  if (token && to.name === 'login') {
    return { name: 'dashboard' }
  }
  const { mustChangePassword } = useAuth()
  if (mustChangePassword.value && to.name !== 'change-password') {
    return { name: 'change-password', query: { forced: '1' } }
  }
  const userInfo = localStorage.getItem('user_info')
  if (to.name === 'admin-users') {
    let role = ''
    if (userInfo) {
      try { role = JSON.parse(userInfo).role } catch { /* */ }
    }
    if (role !== 'admin') {
      return { name: 'dashboard' }
    }
  }
})

export default router
```

- [ ] **Step 5: 更新 Header.vue**

`<script setup>` 替换为：
```typescript
import { useRouter } from 'vue-router'
import { computed } from 'vue'
import { useAuth } from '../composables/useAuth'
import { logout as apiLogout } from '../api/auth'

const router = useRouter()
const { userInfo, isAdmin, clearUser } = useAuth()
const username = computed(() => userInfo.value?.display_name || userInfo.value?.username || '用户')

async function handleLogout() {
  try { await apiLogout() } catch { /* */ }
  clearUser()
  router.push('/login')
}

defineEmits<{ 'toggle-sidebar': [] }>()
```

模板中"退出登录"按钮前添加管理员入口（在 `<span class="text-sm text-gray-500">` 之前）：
```html
<router-link v-if="isAdmin" to="/admin/users" class="text-sm text-primary-600 hover:text-primary-700 transition-colors mr-3">用户管理</router-link>
```

- [ ] **Step 6: 更新 Sidebar.vue**

在 `menuItems` 数组最后添加（在系统设置之后）：
```typescript
const adminItem = { label: '用户管理', path: '/admin/users', icon: 'M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z' }

const userInfo = localStorage.getItem('user_info')
let role = ''
if (userInfo) { try { role = JSON.parse(userInfo).role } catch { /* */ } }
if (role === 'admin') {
  menuItems.push(adminItem)
}
```

注意：由于 `menuItems` 是 `const`，改为 `let` 或用 computed。

- [ ] **Step 7: 验证前端编译**

Run: `cd web-ui && npx vue-tsc --noEmit`
Expected: 无类型错误

- [ ] **Step 8: Commit**

```
feat: add user management page, change password, update login/auth flow
```

---

## Task 9: Chrome 扩展 auth 适配

**Files:**
- Modify: `chrome-extension/background.js`

- [ ] **Step 1: 在 runGreetingLoop 中添加 auth header**

在 `runGreetingLoop` 函数中，所有 `fetch(baseUrl + '/api/...')` 调用前获取 token 并加 header。

将 `var pendingRes = await fetch(baseUrl + '/api/greeting-queue/pending?limit=5');` 替换为：
```javascript
var tokenResult = await new Promise(function (resolve) {
  chrome.storage.local.get(['authToken'], function (r) { resolve(r); });
});
var authHeaders = { 'Content-Type': 'application/json' };
if (tokenResult.authToken) {
  authHeaders['Authorization'] = 'Bearer ' + tokenResult.authToken;
}

var pendingRes = await fetch(baseUrl + '/api/greeting-queue/pending?limit=5', {
  headers: authHeaders
});
```

同样对两个 `fetch(baseUrl + '/api/greeting-queue/report'` 调用添加 headers：
```javascript
await fetch(baseUrl + '/api/greeting-queue/report', {
  method: 'POST',
  headers: authHeaders,
  body: JSON.stringify({ id: item.id, success: result.success, error_msg: result.error_msg || '' })
});
```

- [ ] **Step 2: Commit**

```
fix: add auth headers to Chrome extension greeting loop requests
```

---

## Task 10: Docker 部署文件

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `.dockerignore`

- [ ] **Step 1: 创建 Dockerfile**

```dockerfile
FROM node:20-slim AS frontend-builder
WORKDIR /app/web-ui
COPY web-ui/package.json web-ui/package-lock.json* ./
RUN npm install
COPY web-ui/ .
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY --from=frontend-builder /app/web-ui/dist /app/web-ui/dist

RUN mkdir -p /app/data

EXPOSE 8000
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: 创建 docker-compose.yml**

```yaml
services:
  jobfilter:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    environment:
      - SECRET_KEY=please-change-this-to-a-random-string
      - WEB_USERNAME=admin
      - WEB_PASSWORD=admin123
      - SERVER_PORT=8000
    restart: unless-stopped
```

- [ ] **Step 3: 创建 .dockerignore**

```
venv/
node_modules/
data/
.git/
.opencode/
*.db
__pycache__/
*.pyc
.env
```

- [ ] **Step 4: 测试 Docker 构建**

Run: `docker build -t jobfilter-web .`
Expected: 构建成功

- [ ] **Step 5: Commit**

```
feat: add Dockerfile, docker-compose.yml, .dockerignore
```

---

## Task 11: 端到端验证

- [ ] **Step 1: 启动后端**

Run: `python -m src.app`
Expected: 服务器启动，创建 users.db + admin 用户

- [ ] **Step 2: 测试登录**

```bash
curl -X POST http://localhost:8000/api/auth/login -H "Content-Type: application/json" -d '{"username":"admin","password":"admin123"}'
```
Expected: 返回 JWT token + user info

- [ ] **Step 3: 测试创建用户**

用返回的 token：
```bash
curl -X POST http://localhost:8000/api/admin/users -H "Content-Type: application/json" -H "Authorization: Bearer <token>" -d '{"username":"test1","password":"test123","display_name":"测试用户"}'
```
Expected: 创建成功，data/user_2.db 自动生成

- [ ] **Step 4: 测试前端**

Run: `cd web-ui && npm run dev`
Expected: 登录页正常，admin登录后可看到用户管理，test1 登录后独立数据

- [ ] **Step 5: Commit (如有修复)**
