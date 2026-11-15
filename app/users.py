from typing import Literal

from argon2 import PasswordHasher
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.db import connect
from app.security import check_csrf, require_user

router = APIRouter(prefix="/api/users", tags=["users"])
passwords = PasswordHasher()
Role = Literal["admin", "editor", "reader"]


class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=80, pattern=r"^[\w.-]+$")
    password: str = Field(min_length=12, max_length=256)
    role: Role


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role | None = None
    password: str | None = Field(default=None, min_length=12, max_length=256)
    is_active: bool | None = None


@router.get("")
def list_users(request: Request):
    require_user(request, ("admin",))
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT id,username,role,is_active FROM users ORDER BY username")]


@router.post("", status_code=201)
def create_user(payload: UserCreate, request: Request):
    require_user(request, ("admin",))
    check_csrf(request)
    with connect() as db:
        try:
            cursor = db.execute(
                "INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                (payload.username, passwords.hash(payload.password), payload.role),
            )
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise HTTPException(409, "Username already exists") from exc
            raise
        return {"id": cursor.lastrowid, "username": payload.username, "role": payload.role}


@router.patch("/{user_id}")
def update_user(user_id: int, payload: UserUpdate, request: Request):
    admin = require_user(request, ("admin",))
    check_csrf(request)
    changes = payload.model_dump(exclude_unset=True)
    if any(value is None for value in changes.values()):
        raise HTTPException(422, "Update values cannot be null")
    with connect() as db:
        target = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if target is None:
            raise HTTPException(404, "User not found")
        new_role = changes.get("role", target["role"])
        new_active = changes.get("is_active", bool(target["is_active"]))
        if target["id"] == admin["id"] and (new_role != "admin" or not new_active):
            raise HTTPException(400, "Cannot demote or deactivate yourself")
        if target["role"] == "admin" and (new_role != "admin" or not new_active):
            count = db.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND is_active=1").fetchone()[0]
            if count <= 1:
                raise HTTPException(400, "Cannot deactivate the last active admin")
        if "password" in changes:
            changes["password_hash"] = passwords.hash(changes.pop("password"))
        if changes:
            assignments = ",".join(f"{key}=?" for key in changes)
            db.execute(f"UPDATE users SET {assignments} WHERE id=?", (*changes.values(), user_id))
        return {"id": user_id, "username": target["username"], "role": new_role, "is_active": bool(new_active)}


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, request: Request):
    admin = require_user(request, ("admin",))
    check_csrf(request)
    with connect() as db:
        target = db.execute("SELECT id,role FROM users WHERE id=?", (user_id,)).fetchone()
        if target is None:
            raise HTTPException(404, "User not found")
        if target["id"] == admin["id"]:
            raise HTTPException(400, "Cannot delete yourself")
        if target["role"] == "admin" and db.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND is_active=1").fetchone()[0] <= 1:
            raise HTTPException(400, "Cannot delete the last active admin")
        db.execute("DELETE FROM users WHERE id=?", (user_id,))