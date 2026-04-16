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
