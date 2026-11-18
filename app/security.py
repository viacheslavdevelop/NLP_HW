import os
import secrets

from argon2 import PasswordHasher
from fastapi import HTTPException, Request

from app.db import connect

passwords = PasswordHasher()

def current_user(request: Request):
    user_id = request.session.get("uid")
    if not user_id:
        return None
    with connect() as db:
        return db.execute("SELECT id,username,role,is_active FROM users WHERE id=?", (user_id,)).fetchone()

def require_user(request: Request, roles=("reader", "editor", "admin")):
    user = current_user(request)
    if user is None or not user["is_active"]:
        raise HTTPException(401, "Authentication required")
    if user["role"] not in roles:
        raise HTTPException(403, "Forbidden")
    return user

def check_csrf(request: Request):
    supplied = request.headers.get("x-csrf-token") or request.query_params.get("csrf_token")
    if not supplied or not secrets.compare_digest(supplied, request.session.get("csrf", "")):
        raise HTTPException(403, "Invalid CSRF token")

def bootstrap_admin():
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "")
    if len(password) < 12:
        raise RuntimeError("Set ADMIN_PASSWORD to a value of at least 12 characters")
    with connect() as db:
        existing = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        if existing:
            db.execute("UPDATE users SET role='admin', is_active=1 WHERE id=?", (existing["id"],))
        else:
            db.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'admin')", (username, passwords.hash(password)))