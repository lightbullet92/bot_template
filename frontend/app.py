import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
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
from frontend.dependencies import is_superadmin, check_web_perm
from frontend.routers import (
    auth,
    dashboard,
    profiles,
    access,
    broadcast,
    logs,
    settings as settings_router,
)

# Включаем перехват логов как можно раньше
log_service.install()

WEB_PERM_KEYS = [
    "web.dashboard",
    "web.system_bots",
    "web.profiles",
    "web.access",
    "web.broadcast",
    "web.logs",
    "web.settings",
]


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
    os._exit(0)


app = FastAPI(title="Bot Control Panel", lifespan=lifespan)


# 1. Регистрируем HTTP-middleware проверки прав
@app.middleware("http")
async def inject_permissions(request: Request, call_next):
    perms = set()
    if request.session.get("authenticated"):
        if is_superadmin(request):
            perms = set(WEB_PERM_KEYS)
        else:
            for key in WEB_PERM_KEYS:
                if await check_web_perm(request, key):
                    perms.add(key)
    request.state.perms = perms
    request.state.is_superadmin = is_superadmin(request)
    return await call_next(request)


# 2. Добавляем SessionMiddleware ПОСЛЕ inject_permissions (в Starlette он выполнится первым)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.web.web_secret_key,
    max_age=86400,
)

# Автоподгрузка стилей из frontend/styles
Path("frontend/styles").mkdir(parents=True, exist_ok=True)
app.mount("/styles", StaticFiles(directory="frontend/styles"), name="styles")

# Подключение корневой директории templates
templates = Jinja2Templates(directory="templates")
templates.env.globals["get_css_files"] = get_css_files
templates.env.globals["t"] = lambda key, request: i18n.get(
    key, lang=request.session.get("lang", "ru")
)
app.state.templates = templates

# Регистрация всех роутеров
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(profiles.router)
app.include_router(access.router)
app.include_router(broadcast.router)
app.include_router(logs.router)
app.include_router(settings_router.router)
