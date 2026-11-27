import re
import secrets
from pathlib import Path

from argon2.exceptions import VerificationError
from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import connect
from app.discovery import visible_tags
from app.markdown_render import render_markdown
from app.pages import checked_path, get_page, list_pages, set_tags
from app.security import current_user, passwords, require_user

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))

ROLES = ("reader", "editor", "admin")
USERNAME_RE = re.compile(r"^[\w.-]+$")
NOTICES = {
    "created": "Пользователь создан.",
    "role": "Роль обновлена.",
    "status": "Статус пользователя обновлён.",
    "password": "Пароль обновлён.",
    "deleted": "Пользователь удалён.",
}


def _csrf_token(request: Request) -> str:
    return request.session.setdefault("csrf", secrets.token_urlsafe(32))


def _check_csrf(request: Request, supplied: str) -> None:
    if not supplied or not secrets.compare_digest(supplied, request.session.get("csrf", "")):
        raise HTTPException(403, "Invalid CSRF token")


def _build_tree(pages):
    root = []
    nodes = {}
    for page in pages:
        parent = root
        prefix = ""
        for part in page["path"].split("/"):
            prefix = f"{prefix}/{part}" if prefix else part
            node = nodes.get(prefix)
            if node is None:
                node = {"name": part, "path": None, "title": part, "children": []}
                nodes[prefix] = node
                parent.append(node)
            parent = node["children"]
        node["path"] = page["path"]
        node["title"] = page["title"]
    return root


def _breadcrumbs(path, pages):
    existing = {page["path"] for page in pages}
    parts = path.split("/")
    return [
        {"name": part, "path": "/".join(parts[: index + 1]), "exists": "/".join(parts[: index + 1]) in existing}
        for index, part in enumerate(parts)
    ]


def _context(request: Request, *, user=None, pages=None, tags=None, **extra):
    if user is None:
        row = current_user(request)
        user = dict(row) if row is not None and row["is_active"] else None
    elif not isinstance(user, dict):
        user = dict(user)
    if user is not None:
        if pages is None:
            pages = list_pages(request)
        if tags is None:
            tags = visible_tags(request)
    else:
        pages = pages or []
        tags = tags or []
    return {
        "request": request,
        "user": user,
        "csrf_token": _csrf_token(request),
        "pages": pages,
        "tags": tags,
        "nav_tree": _build_tree(pages),
        "nav_tags": tags,
        **extra,
    }


def _render(request, template, *, status_code=200, user=None, pages=None, **extra):
    return templates.TemplateResponse(
        request,
        template,
        _context(request, user=user, pages=pages, **extra),
        status_code=status_code,
    )


ERROR_TITLES = {
    400: "Некорректный запрос",
    401: "Требуется вход",
    403: "Доступ запрещён",
    404: "Страница не найдена",
    409: "Конфликт данных",
    422: "Некорректные данные",
    500: "Ошибка сервера",
}

ERROR_MESSAGES = {
    400: "Проверьте введённые данные и попробуйте снова.",
    403: "У вас нет прав для этого действия или истекла проверка безопасности. Обновите страницу.",
    404: "Возможно, страница была удалена или путь указан неверно.",
    409: "Такая запись уже существует.",
    422: "Проверьте введённые значения.",
    500: "Что-то пошло не так. Попробуйте позже.",
}


def render_error(request: Request, status_code: int, detail=None):
    return _render(
        request,
        "error.html",
        status_code=status_code,
        title=ERROR_TITLES.get(status_code, "Ошибка"),
        message=ERROR_MESSAGES.get(status_code, str(detail) if detail else "Что-то пошло не так."),
    )


def _users(request: Request):
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT id,username,role,is_active FROM users ORDER BY username")]


def _render_users(request: Request, *, status_code=200, error=None, notice=None, form=None):
    admin = require_user(request, ("admin",))
    return _render(
        request,
        "users.html",
        status_code=status_code,
        user=admin,
        users=_users(request),
        error=error,
        notice=NOTICES.get(notice),
        form=form or {"username": "", "role": "reader"},
    )


def _validate_user_form(username: str, password: str, role: str):
    username = username.strip()
    if not 1 <= len(username) <= 80 or not USERNAME_RE.fullmatch(username):
        return "Логин должен содержать 1–80 символов: буквы, цифры, «.», «-» и «_».", username
    if len(password) < 12:
        return "Пароль должен содержать не менее 12 символов.", username
    if role not in ROLES:
        return "Некорректная роль пользователя.", username
    return None, username


def _active_admins(db):
    return db.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND is_active=1").fetchone()[0]


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    user = require_user(request)
    pages = list_pages(request)
    return _render(request, "index.html", user=user, pages=pages)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    user = current_user(request)
    if user is not None and user["is_active"]:
        return RedirectResponse("/", status_code=303)
    return _render(request, "login.html")


@router.post("/login")
def login_form(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
):
    _check_csrf(request, csrf_token)
    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE username=? AND is_active=1", (username,)).fetchone()
    valid = False
    if user is not None:
        try:
            valid = passwords.verify(user["password_hash"], password)
        except VerificationError:
            valid = False
    if not valid:
        return _render(
            request,
            "login.html",
            status_code=401,
            error="Неверный логин или пароль.",
            username=username,
        )
    request.session.clear()
    request.session.update(uid=user["id"], csrf=secrets.token_urlsafe(32))
    return RedirectResponse("/", status_code=303)


@router.post("/logout")
def logout_form(request: Request, csrf_token: str = Form(...)):
    require_user(request)
    _check_csrf(request, csrf_token)
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


@router.get("/search", response_class=HTMLResponse)
def search_page(request: Request, q: str = ""):
    user = require_user(request)
    pages = list_pages(request, q=q) if q else []
    return _render(request, "search.html", user=user, pages=pages, q=q)


@router.get("/tags/{slug}", response_class=HTMLResponse)
def tag_page(slug: str, request: Request):
    user = require_user(request)
    tags = visible_tags(request)
    tag = next((item for item in tags if item["slug"] == slug), None)
    if tag is None:
        raise HTTPException(404, "Tag not found")
    pages = list_pages(request, tag=slug)
    return _render(request, "tag.html", user=user, pages=pages, tag=tag)


@router.get("/users", response_class=HTMLResponse)
def users_page(request: Request):
    return _render_users(request, notice=request.query_params.get("ok"))


@router.post("/users")
def create_user_form(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    csrf_token: str = Form(...),
):
    require_user(request, ("admin",))
    _check_csrf(request, csrf_token)
    error, username = _validate_user_form(username, password, role)
    if error:
        return _render_users(
            request,
            status_code=400,
            error=error,
            form={"username": username, "role": role},
        )
    with connect() as db:
        if db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
            return _render_users(
                request,
                status_code=409,
                error=f"Пользователь «{username}» уже существует.",
                form={"username": username, "role": role},
            )
        db.execute(
            "INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
            (username, passwords.hash(password), role),
        )
    return RedirectResponse("/users?ok=created", status_code=303)


@router.post("/users/{user_id}/role")
def update_user_role_form(
    user_id: int,
    request: Request,
    role: str = Form(...),
    csrf_token: str = Form(...),
):
    admin = require_user(request, ("admin",))
    _check_csrf(request, csrf_token)
    if role not in ROLES:
        return _render_users(request, status_code=400, error="Некорректная роль пользователя.")
    with connect() as db:
        target = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if target is None:
            raise HTTPException(404, "User not found")
        if target["id"] == admin["id"] and role != "admin":
            return _render_users(request, status_code=400, error="Нельзя лишить себя роли администратора.")
        if target["role"] == "admin" and target["is_active"] and role != "admin" and _active_admins(db) <= 1:
            return _render_users(request, status_code=400, error="Нельзя убрать последнего активного администратора.")
        db.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
    return RedirectResponse("/users?ok=role", status_code=303)


@router.post("/users/{user_id}/active")
def toggle_user_active_form(user_id: int, request: Request, csrf_token: str = Form(...)):
    admin = require_user(request, ("admin",))
    _check_csrf(request, csrf_token)
    with connect() as db:
        target = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if target is None:
            raise HTTPException(404, "User not found")
        if target["id"] == admin["id"]:
            return _render_users(request, status_code=400, error="Нельзя отключить собственную учётную запись.")
        new_active = 0 if target["is_active"] else 1
        if target["role"] == "admin" and not new_active and _active_admins(db) <= 1:
            return _render_users(request, status_code=400, error="Нельзя отключить последнего активного администратора.")
        db.execute("UPDATE users SET is_active=? WHERE id=?", (new_active, user_id))
    return RedirectResponse("/users?ok=status", status_code=303)


@router.post("/users/{user_id}/password")
def reset_user_password_form(
    user_id: int,
    request: Request,
    password: str = Form(...),
    csrf_token: str = Form(...),
):
    require_user(request, ("admin",))
    _check_csrf(request, csrf_token)
    if len(password) < 12:
        return _render_users(request, status_code=400, error="Пароль должен содержать не менее 12 символов.")
    with connect() as db:
        target = db.execute("SELECT id FROM users WHERE id=?", (user_id,)).fetchone()
        if target is None:
            raise HTTPException(404, "User not found")
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (passwords.hash(password), user_id))
    return RedirectResponse("/users?ok=password", status_code=303)


@router.post("/users/{user_id}/delete")
def delete_user_form(user_id: int, request: Request, csrf_token: str = Form(...)):
    admin = require_user(request, ("admin",))
    _check_csrf(request, csrf_token)
    with connect() as db:
        target = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if target is None:
            raise HTTPException(404, "User not found")
        if target["id"] == admin["id"]:
            return _render_users(request, status_code=400, error="Нельзя удалить собственную учётную запись.")
        if target["role"] == "admin" and target["is_active"] and _active_admins(db) <= 1:
            return _render_users(request, status_code=400, error="Нельзя удалить последнего активного администратора.")
        db.execute("DELETE FROM users WHERE id=?", (user_id,))
    return RedirectResponse("/users?ok=deleted", status_code=303)


@router.get("/pages/new", response_class=HTMLResponse)
def new_page(request: Request):
    user = require_user(request, ("editor", "admin"))
    values = {"path": "", "title": "", "tags": "", "body_md": ""}
    return _render(request, "page_form.html", user=user, page=None, values=values)


@router.post("/pages/new")
def create_page_form(
    request: Request,
    path: str = Form(...),
    title: str = Form(...),
    tags: str = Form(""),
    body_md: str = Form(""),
    csrf_token: str = Form(...),
):
    user = require_user(request, ("editor", "admin"))
    _check_csrf(request, csrf_token)
    values = {"path": path, "title": title, "tags": tags, "body_md": body_md}
    try:
        safe_path = checked_path(path)
    except HTTPException as exc:
        return _render(request, "page_form.html", status_code=422, user=user, page=None, values=values, error=str(exc.detail))
    with connect() as db:
        if db.execute("SELECT id FROM pages WHERE path=?", (safe_path,)).fetchone():
            return _render(
                request,
                "page_form.html",
                status_code=409,
                user=user,
                page=None,
                values=values,
                error="Страница с таким путём уже существует.",
            )
        cursor = db.execute(
            "INSERT INTO pages(path,title,body_md,search_text) VALUES(?,?,?,?)",
            (safe_path, title.strip(), body_md, (title + " " + body_md).casefold()),
        )
        set_tags(db, cursor.lastrowid, tags)
    return RedirectResponse(f"/pages/{safe_path}", status_code=303)


@router.post("/pages/preview")
def preview_markdown(request: Request, body_md: str = Form("")):
    require_user(request, ("editor", "admin"))
    return HTMLResponse(render_markdown(body_md), headers={"Cache-Control": "no-store"})


@router.get("/edit/{path:path}", response_class=HTMLResponse)
def edit_page(path: str, request: Request):
    user = require_user(request, ("editor", "admin"))
    page = get_page(path, request)
    values = {
        "path": page["path"],
        "title": page["title"],
        "tags": ", ".join(page["tags"]),
        "body_md": page["body_md"],
    }
    return _render(request, "page_form.html", user=user, page=page, values=values)


@router.post("/edit/{path:path}")
def save_page_form(
    path: str,
    request: Request,
    title: str = Form(...),
    tags: str = Form(""),
    body_md: str = Form(""),
    csrf_token: str = Form(...),
):
    require_user(request, ("editor", "admin"))
    _check_csrf(request, csrf_token)
    safe_path = checked_path(path)
    with connect() as db:
        page = db.execute("SELECT id FROM pages WHERE path=?", (safe_path,)).fetchone()
        if page is None:
            raise HTTPException(404, "Page not found")
        db.execute(
            "UPDATE pages SET title=?,body_md=?,search_text=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (title.strip(), body_md, (title + " " + body_md).casefold(), page["id"]),
        )
        set_tags(db, page["id"], tags)
    return RedirectResponse(f"/pages/{safe_path}", status_code=303)


@router.post("/delete/{path:path}")
def delete_page_form(path: str, request: Request, csrf_token: str = Form(...)):
    require_user(request, ("editor", "admin"))
    _check_csrf(request, csrf_token)
    safe_path = checked_path(path)
    with connect() as db:
        if not db.execute("DELETE FROM pages WHERE path=?", (safe_path,)).rowcount:
            raise HTTPException(404, "Page not found")
    return RedirectResponse("/", status_code=303)


@router.get("/export")
def export_page(request: Request):
    require_user(request, ("admin",))
    return RedirectResponse("/api/export", status_code=303)


@router.get("/pages/{path:path}", response_class=HTMLResponse)
def view_page(path: str, request: Request):
    user = require_user(request)
    page = get_page(path, request)
    pages = list_pages(request)
    breadcrumbs = _breadcrumbs(page["path"], pages)
    if breadcrumbs:
        breadcrumbs[-1]["name"] = page["title"]
    return _render(
        request,
        "page_view.html",
        user=user,
        pages=pages,
        page=page,
        breadcrumbs=breadcrumbs,
        current_path=page["path"],
    )
