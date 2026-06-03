"""用户认证 — JWT 简易版"""
import hashlib
import secrets
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from db.database import async_session
from sqlalchemy import text

router = APIRouter()


# ══════ 简易 Token (HMAC) ══════
SECRET = secrets.token_hex(32)
_tokens = {}  # token → {username, expires}

def _make_token(username: str) -> str:
    token = hashlib.sha256(f"{username}:{SECRET}:{datetime.now().isoformat()}".encode()).hexdigest()
    _tokens[token] = {"username": username, "expires": datetime.now() + timedelta(days=7)}
    return token

def _verify_token(token: str) -> str | None:
    entry = _tokens.get(token)
    if not entry or entry["expires"] < datetime.now():
        _tokens.pop(token, None)
        return None
    return entry["username"]


# ══════ Models ══════
class AuthRequest(BaseModel):
    username: str
    password: str


class AuthResponse(BaseModel):
    token: str
    username: str


# ══════ Routes ══════
@router.post("/auth/register")
async def register(req: AuthRequest):
    if len(req.password) < 6:
        raise HTTPException(400, "密码至少6位")
    async with async_session() as s:
        exists = (await s.execute(text("SELECT 1 FROM users WHERE username=:u"), {"u": req.username})).scalar()
        if exists:
            raise HTTPException(400, "用户名已存在")
        await s.execute(text("""
            INSERT INTO users (username, password_hash, created_at)
            VALUES (:u, :p, now())
        """), {"u": req.username, "p": hashlib.sha256(req.password.encode()).hexdigest()})
        await s.commit()
    token = _make_token(req.username)
    return AuthResponse(token=token, username=req.username)


@router.post("/auth/login")
async def login(req: AuthRequest):
    async with async_session() as s:
        row = (await s.execute(text("""
            SELECT password_hash FROM users WHERE username=:u
        """), {"u": req.username})).fetchone()
        if not row or row[0] != hashlib.sha256(req.password.encode()).hexdigest():
            raise HTTPException(401, "用户名或密码错误")
    token = _make_token(req.username)
    return AuthResponse(token=token, username=req.username)


@router.get("/auth/me")
async def me(token: str = ""):
    username = _verify_token(token)
    if not username:
        raise HTTPException(401, "未登录或token过期")
    return {"username": username}
