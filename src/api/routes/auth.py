from fastapi import APIRouter, HTTPException, Request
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
def login(credentials: dict):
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
