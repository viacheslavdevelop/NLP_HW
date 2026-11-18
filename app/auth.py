import secrets

from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Form, HTTPException, Request, Response

from app.db import connect
from app.security import check_csrf, passwords, require_user

router = APIRouter(tags=["authentication"])


@router.get("/api/auth/csrf")
def csrf_token(request: Request):
    request.session.setdefault("csrf", secrets.token_urlsafe(32))
    return {"csrf_token": request.session["csrf"]}


@router.post("/api/auth/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    check_csrf(request)
    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE username=? AND is_active=1", (username,)).fetchone()
    if user is None:
        raise HTTPException(401, "Invalid credentials")
    try:
        passwords.verify(user["password_hash"], password)
    except VerifyMismatchError as exc:
        raise HTTPException(401, "Invalid credentials") from exc
    request.session.clear()
    request.session.update(uid=user["id"], csrf=secrets.token_urlsafe(32))
    return {"id": user["id"], "username": user["username"], "role": user["role"]}


@router.post("/api/auth/logout", status_code=204)
def logout(request: Request):
    require_user(request)
    check_csrf(request)
    request.session.clear()
    return Response(status_code=204)


@router.get("/api/auth/me")
def me(request: Request):
    return dict(require_user(request))
