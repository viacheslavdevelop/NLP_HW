import io
import zipfile
from pathlib import PurePosixPath

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.db import connect
from app.pages import checked_path, get_tags, list_pages
from app.security import require_user

router = APIRouter(prefix="/api", tags=["navigation"])

@router.get("/search")
def search(request: Request, q: str):
    return list_pages(request, q=q)

def visible_tags(request: Request):
    user = require_user(request)
    with connect() as db:
        if user["role"] == "reader":
            rows = db.execute(
                """
                SELECT DISTINCT t.slug, t.name
                FROM tags t
                JOIN page_tags pt ON pt.tag_id = t.id
                JOIN page_tags public_pt ON public_pt.page_id = pt.page_id
                JOIN tags public_tag ON public_tag.id = public_pt.tag_id AND public_tag.slug = 'public'
                ORDER BY t.name
                """
            )
        else:
            rows = db.execute("SELECT slug,name FROM tags ORDER BY name")
        return [dict(row) for row in rows]


@router.get("/tags")
def tags(request: Request):
    return visible_tags(request)

@router.get("/tags/{slug}/pages")
def tagged_pages(slug: str, request: Request):
    return list_pages(request, tag=slug)

@router.get("/tree")
def tree(request: Request):
    root = {}
    for page in list_pages(request):
        node = root
        for part in page["path"].split("/"):
            node = node.setdefault(part, {})
        node["_path"] = page["path"]
    return root

@router.get("/export")
def export(request: Request):
    require_user(request, ("admin",))
    buffer = io.BytesIO()
    with connect() as db, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for page in db.execute("SELECT * FROM pages ORDER BY path"):
            path = checked_path(page["path"])
            tags = ", ".join(get_tags(db, page["id"]))
            text = f"---\ntitle: {page['title']}\npath: {path}\ntags: {tags}\nupdated_at: {page['updated_at']}\n---\n\n{page['body_md']}"
            archive.writestr(str(PurePosixPath(path + ".md")), text)
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=miniwiki-export.zip"})