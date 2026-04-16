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
