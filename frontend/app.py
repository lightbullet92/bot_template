from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from config import settings
from core.i18n import i18n
from core.database.session import init_db
from core.services.log_service import log_service
from core.services.access_service import access_service
from core.services.bot_manager import bot_manager
from core.services.custom_bot_manager import custom_bot_manager
from frontend.routers import (
    auth,
    dashboard,
    profiles,
    access,
    broadcast,
    logs,
    settings as settings_router,
)

log_service.install()


def get_css_files() -> list[str]:
    """Автоматически находит все .css файлы в frontend/styles."""
    styles_dir = Path("frontend/styles")
    if not styles_dir.exists():
        return []
    return sorted([f"/styles/{f.name}" for f in styles_dir.glob("*.css")])


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await access_service.init_defaults()

    await bot_manager.start_autostart_bots()
    await custom_bot_manager.start_autostart_bots()

    yield

    await custom_bot_manager.stop_all()
    await bot_manager.stop_all()


app = FastAPI(title="Bot Control Panel", lifespan=lifespan)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.web.web_secret_key,
    max_age=86400,
)

Path("frontend/styles").mkdir(parents=True, exist_ok=True)
app.mount("/styles", StaticFiles(directory="frontend/styles"), name="styles")

templates = Jinja2Templates(directory="templates")
templates.env.globals["get_css_files"] = get_css_files
templates.env.globals["t"] = lambda key, request: i18n.get(
    key, lang=request.session.get("lang", "ru")
)
app.state.templates = templates

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(profiles.router)
app.include_router(access.router)
app.include_router(broadcast.router)
app.include_router(logs.router)
app.include_router(settings_router.router)
