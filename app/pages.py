import re

from fastapi import APIRouter, Form, HTTPException, Request

from app.db import connect
from app.markdown_render import render_markdown
from app.security import check_csrf, require_user

router = APIRouter(prefix="/api/pages", tags=["pages"])

def checked_path(path):
    path = path.strip("/")
    if not path or len(path) > 500 or any(part in {".", ".."} or not re.fullmatch(r"[\w.-]+", part) for part in path.split("/")):
        raise HTTPException(422, "Invalid page path")
    return path

def get_tags(db, page_id):
    return [row[0] for row in db.execute("SELECT t.slug FROM tags t JOIN page_tags pt ON t.id=pt.tag_id WHERE pt.page_id=?", (page_id,))]

def set_tags(db, page_id, values):
    db.execute("DELETE FROM page_tags WHERE page_id=?", (page_id,))
    for name in sorted({value.strip().lower() for value in values.split(",") if value.strip()}):
        slug = re.sub(r"[^\w-]+", "-", name, flags=re.UNICODE).strip("-")[:80]
        if slug:
            db.execute("INSERT OR IGNORE INTO tags(name,slug) VALUES(?,?)", (name[:80], slug))
            tag_id = db.execute("SELECT id FROM tags WHERE slug=?", (slug,)).fetchone()[0]
            db.execute("INSERT OR IGNORE INTO page_tags(page_id,tag_id) VALUES(?,?)", (page_id, tag_id))

@router.get("")
def list_pages(request: Request, q: str = "", tag: str = ""):
    user = require_user(request)
    with connect() as db:
        rows = db.execute("SELECT DISTINCT p.* FROM pages p LEFT JOIN page_tags pt ON p.id=pt.page_id LEFT JOIN tags t ON t.id=pt.tag_id WHERE (?='' OR p.search_text LIKE '%'||?||'%') AND (?='' OR t.slug=?) ORDER BY p.path", (q.casefold(), q.casefold(), tag, tag)).fetchall()
        return [{**dict(page), "tags": get_tags(db, page["id"])} for page in rows if user["role"] != "reader" or "public" in get_tags(db, page["id"])]

@router.post("", status_code=201)
def create_page(request: Request, path: str = Form(...), title: str = Form(...), body_md: str = Form(""), tags: str = Form("")):
    require_user(request, ("editor", "admin"))
    check_csrf(request)
    with connect() as db:
        try:
            cursor = db.execute("INSERT INTO pages(path,title,body_md,search_text) VALUES(?,?,?,?)", (checked_path(path), title.strip(), body_md, (title + " " + body_md).casefold()))
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise HTTPException(409, "Page already exists") from exc
            raise
        set_tags(db, cursor.lastrowid, tags)
    return {"path": checked_path(path), "title": title}

@router.get("/{path:path}/tags")
def get_page_tags(path: str, request: Request):
    user = require_user(request)
    with connect() as db:
        page = db.execute("SELECT id FROM pages WHERE path=?", (checked_path(path),)).fetchone()
        if page is None or (user["role"] == "reader" and "public" not in get_tags(db, page["id"])):
            raise HTTPException(404, "Page not found")
        return {"path": checked_path(path), "tags": get_tags(db, page["id"])}

@router.get("/{path:path}")
def get_page(path: str, request: Request):
    user = require_user(request)
    with connect() as db:
        page = db.execute("SELECT * FROM pages WHERE path=?", (checked_path(path),)).fetchone()
        if page is None or (user["role"] == "reader" and "public" not in get_tags(db, page["id"])):
            raise HTTPException(404, "Page not found")
        return {**dict(page), "html": render_markdown(page["body_md"]), "tags": get_tags(db, page["id"])}

@router.put("/{path:path}")
def update_page(path: str, request: Request, title: str = Form(...), body_md: str = Form(...), tags: str = Form("")):
    require_user(request, ("editor", "admin"))
    check_csrf(request)
    with connect() as db:
        page = db.execute("SELECT id FROM pages WHERE path=?", (checked_path(path),)).fetchone()
        if page is None:
            raise HTTPException(404, "Page not found")
        db.execute("UPDATE pages SET title=?,body_md=?,search_text=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (title, body_md, (title + " " + body_md).casefold(), page["id"]))
        set_tags(db, page["id"], tags)
    return {"path": checked_path(path), "title": title}

@router.delete("/{path:path}", status_code=204)
def delete_page(path: str, request: Request):
    require_user(request, ("editor", "admin"))
    check_csrf(request)
    with connect() as db:
        if not db.execute("DELETE FROM pages WHERE path=?", (checked_path(path),)).rowcount:
            raise HTTPException(404, "Page not found")