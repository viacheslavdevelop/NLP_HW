import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from app.auth import router as auth_router
from app.db import init_db
from app.discovery import router as discovery_router
from app.pages import router as pages_router
from app.security import bootstrap_admin
from app.ui import router as ui_router
from app.users import router as users_router


@asynccontextmanager
async def lifespan(app):
    init_db()
    bootstrap_admin()
    yield

app = FastAPI(title="MiniWiki API", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY", "dev-secret-change-me"), session_cookie="miniwiki_session", same_site="lax", https_only=os.getenv("ENVIRONMENT") == "production")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
app.include_router(pages_router)
app.include_router(auth_router)
app.include_router(discovery_router)
app.include_router(ui_router)
app.include_router(users_router)

@app.get("/health")
def health():
    return {"status": "ok"}

