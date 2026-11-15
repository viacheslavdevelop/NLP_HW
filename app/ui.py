import html
import secrets

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.db import connect
from app.pages import checked_path, get_page, list_pages, set_tags
from app.security import current_user, require_user

router = APIRouter(tags=["web"])


def layout(title, content, user):
    username = html.escape(user["username"])
    return HTMLResponse(f"<!doctype html><html lang='ru'><meta charset='utf-8'><title>{html.escape(title)}</title><link rel='stylesheet' href='/static/style.css'><main><nav><a href='/'>MiniWiki</a> · <a href='/search'>Поиск</a> · <a href='/api/docs'>API</a> · <span>{username}</span></nav><hr>{content}</main></html>")


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    user = current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    pages = list_pages(request)
    links = "".join(f"<li><a href='/pages/{html.escape(p['path'], quote=True)}'>{html.escape(p['title'])}</a> <small>{html.escape(', '.join(p['tags']))}</small></li>" for p in pages)
    create = "<p><a href='/pages/new'>Создать страницу</a></p>" if user["role"] in ("editor", "admin") else ""
    export = "<a href='/api/export'>Экспорт ZIP</a>" if user["role"] == "admin" else ""
    return layout("MiniWiki", f"<h1>Страницы</h1>{create}<ul>{links}</ul>{export}", user)


@router.get("/pages/new", response_class=HTMLResponse)
def new_page(request: Request):
    user = require_user(request, ("editor", "admin"))
    token = request.session.setdefault("csrf", secrets.token_urlsafe(32))
    form = f"<h1>Новая страница</h1><form method='post'><input type='hidden' name='csrf_token' value='{token}'><label>Путь <input name='path' required placeholder='docs/nlp'></label><label>Заголовок <input name='title' required></label><label>Теги, через запятую <input name='tags'></label><label>Markdown <textarea name='body_md' rows='18'></textarea></label><button>Сохранить</button></form>"
    return layout("Новая страница", form, user)


@router.post("/pages/new")
def create_page(request: Request, path: str = Form(...), title: str = Form(...), tags: str = Form(""), body_md: str = Form(""), csrf_token: str = Form(...)):
    require_user(request, ("editor", "admin"))
    if not secrets.compare_digest(csrf_token, request.session.get("csrf", "")):
        raise HTTPException(403, "Invalid CSRF token")
    path = checked_path(path)
    with connect() as db:
        try:
            cursor = db.execute("INSERT INTO pages(path,title,body_md,search_text) VALUES(?,?,?,?)", (path, title.strip(), body_md, (title + " " + body_md).casefold()))
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise HTTPException(409, "Page already exists") from exc
            raise
        set_tags(db, cursor.lastrowid, tags)
    return RedirectResponse(f"/pages/{path}", status_code=303)


@router.get("/edit/{path:path}", response_class=HTMLResponse)
def edit_page(path: str, request: Request):
    user = require_user(request, ("editor", "admin"))
    page = get_page(path, request)
    token = request.session.setdefault("csrf", secrets.token_urlsafe(32))
    form = (
        f"<h1>Редактирование</h1><form method='post'>"
        f"<input type='hidden' name='csrf_token' value='{token}'>"
        f"<label>Заголовок <input name='title' value='{html.escape(page['title'], quote=True)}' required></label>"
        f"<label>Теги <input name='tags' value='{html.escape(', '.join(page['tags']), quote=True)}'></label>"
        f"<label>Markdown <textarea name='body_md' rows='18'>{html.escape(page['body_md'])}</textarea></label>"
        f"<button>Сохранить</button></form>"
    )
    return layout("Редактирование", form, user)


@router.post("/edit/{path:path}")
def save_page(path: str, request: Request, title: str = Form(...), tags: str = Form(""), body_md: str = Form(""), csrf_token: str = Form(...)):
    require_user(request, ("editor", "admin"))
    if not secrets.compare_digest(csrf_token, request.session.get("csrf", "")):
        raise HTTPException(403, "Invalid CSRF token")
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


@router.get("/pages/{path:path}", response_class=HTMLResponse)
def view_page(path: str, request: Request):
    user = require_user(request)
    page = get_page(path, request)
    edit = f"<p><a href='/edit/{html.escape(page['path'], quote=True)}'>Редактировать</a></p>" if user["role"] in ("editor", "admin") else ""
    content = f"<h1>{html.escape(page['title'])}</h1><small>{html.escape(', '.join(page['tags']))}</small>{edit}<article>{page['html']}</article>"
    return layout(page["title"], content, user)


@router.get("/search", response_class=HTMLResponse)
def search_page(request: Request, q: str = ""):
    user = require_user(request)
    pages = list_pages(request, q=q)
    links = "".join(f"<li><a href='/pages/{html.escape(p['path'], quote=True)}'>{html.escape(p['title'])}</a></li>" for p in pages)
    return layout("Поиск", f"<h1>Поиск</h1><form><input name='q' value='{html.escape(q, quote=True)}'><button>Найти</button></form><ul>{links}</ul>", user)
