import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.auth import router as auth_router
from app.db import init_db
from app.discovery import router as discovery_router
from app.pages import router as pages_router
from app.security import bootstrap_admin
from app.ui import render_error
from app.ui import router as ui_router
from app.users import router as users_router


@asynccontextmanager
async def lifespan(app):
    init_db()
    bootstrap_admin()
    yield

app = FastAPI(title="MiniWiki API", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY", "dev-secret-change-me"), session_cookie="miniwiki_session", max_age=7 * 24 * 3600, same_site="lax", https_only=os.getenv("ENVIRONMENT") == "production")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(pages_router)
app.include_router(auth_router)
app.include_router(discovery_router)
app.include_router(ui_router)
app.include_router(users_router)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/") or request.url.path == "/health":
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)
    if exc.status_code == 401:
        return RedirectResponse("/login", status_code=303)
    return render_error(request, exc.status_code, exc.detail)


@app.get("/health")
def health():
    return {"status": "ok"}

