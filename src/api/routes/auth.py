from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import JSONResponse

from src.infrastructure.config import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
def login(credentials: dict):
    username = credentials.get("username", "")
    password = credentials.get("password", "")
    if username == settings.web_username and password == settings.web_password:
        response = JSONResponse(content={"code": 0, "message": "success", "data": {"username": username}})
        response.set_cookie(key="auth_token", value="authenticated", httponly=True)
        return response
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.get("/status")
def status(response: Response):
    auth_cookie = response.cookies.get("auth_token") if hasattr(response, "cookies") else None
    return {"code": 0, "message": "success", "data": {"authenticated": auth_cookie == "authenticated"}}
