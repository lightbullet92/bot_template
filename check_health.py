import asyncio
import importlib
import sys
from pathlib import Path

REQUIRED_DIRS = [
    "config",
    "locales/ru",
    "locales/en",
    "templates",
    "templates/partials",
    "core/database",
    "core/services",
    "core/services/custom_bots",
    "core/templates",
    "bots/telegram/handlers",
    "bots/telegram/middlewares",
    "bots/telegram/filters",
    "bots/discord/cogs",
    "frontend/routers",
    "frontend/styles",
]

REQUIRED_FILES = [
    ".env",
    "main.py",
    "config/__init__.py",
    "config/api.py",
    "config/database.py",
    "config/proxy.py",
    "config/noproxy.py",
    "config/web.py",
    "core/i18n.py",
    "core/database/models.py",
    "core/database/session.py",
    "core/services/user_service.py",
    "core/services/access_service.py",
    "core/services/bot_manager.py",
    "core/services/custom_bot_manager.py",
    "core/services/broadcast_service.py",
    "core/services/env_service.py",
    "core/services/log_service.py",
    "core/templates/tg_bot.py.tpl",
    "core/templates/discord_bot.py.tpl",
    "core/templates/systemd.service.tpl",
    "templates/base.html",
    "templates/login.html",
    "templates/dashboard.html",
    "templates/bot_editor.html",
    "templates/profiles.html",
    "templates/access.html",
    "templates/broadcast.html",
    "templates/logs.html",
    "templates/settings.html",
    "templates/partials/header.html",
    "templates/partials/footer.html",
    "templates/partials/macros.html",
    "frontend/styles/main.css",
    "frontend/app.py",
]

MODULES_TO_IMPORT = [
    "config",
    "core.i18n",
    "core.database.models",
    "core.database.session",
    "core.services.user_service",
    "core.services.access_service",
    "core.services.bot_manager",
    "core.services.custom_bot_manager",
    "core.services.broadcast_service",
    "bots.telegram.bot",
    "bots.discord.bot",
    "frontend.app",
]


def print_status(ok: bool, label: str, detail: str = ""):
    mark = "✅" if ok else "❌"
    suffix = f" -> {detail}" if detail else ""
    print(f"{mark} {label}{suffix}")


async def check_database() -> bool:
    try:
        from sqlalchemy import text
        from core.database.session import engine, init_db

        await init_db()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print_status(False, "Подключение к БД", f"{type(e).__name__}: {e}")
        return False


async def main() -> int:
    errors = 0
    print("=== 1. Проверка директорий ===")
    for d in REQUIRED_DIRS:
        if not Path(d).is_dir():
            errors += 1
            print_status(False, f"Папка отсутствует: {d}")
    if errors == 0:
        print_status(True, f"Все {len(REQUIRED_DIRS)} директорий на месте")

    print("\n=== 2. Проверка обязательных файлов ===")
    missing_files = [f for f in REQUIRED_FILES if not Path(f).is_file()]
    if missing_files:
        for f in missing_files:
            errors += 1
            print_status(False, f"Файл отсутствует: {f}")
    else:
        print_status(True, f"Все {len(REQUIRED_FILES)} файлов на месте")

    print("\n=== 3. Проверка импортов модулей ===")
    for mod in MODULES_TO_IMPORT:
        try:
            importlib.import_module(mod)
        except Exception as e:
            errors += 1
            print_status(False, f"Ошибка импорта {mod}", f"{type(e).__name__}: {e}")
    if errors == 0:
        print_status(True, "Все модули успешно импортированы без синтаксических ошибок")

    print("\n=== 4. Проверка конфигурации и БД ===")
    try:
        from config import settings
        print_status(True, f"Движок БД: {settings.db.db_type}")
        print_status(True, f"Веб-панель: http://{settings.web.web_host}:{settings.web.web_port}")
        print_status(True, f"Прокси: {'Включен (' + (settings.proxy.full_url or 'нет URL') + ')' if settings.proxy.use_proxy else 'Выключен'}")
        print_status(True, f"NO_PROXY: {settings.noproxy.as_string}")

        if not settings.api.tg_bot_token:
            print("⚠️  Предупреждение: TG_BOT_TOKEN не задан в .env")
        if not settings.api.discord_bot_token:
            print("⚠️  Предупреждение: DISCORD_BOT_TOKEN не задан в .env")

        db_ok = await check_database()
        if db_ok:
            print_status(True, "Подключение к БД и инициализация таблиц прошли успешно")
        else:
            errors += 1
    except Exception as e:
        errors += 1
        print_status(False, "Ошибка загрузки настроек", f"{type(e).__name__}: {e}")

    print("\n" + "=" * 40)
    if errors == 0:
        print("🎉 Диагностика пройдена! Проект готов к запуску: python main.py")
        return 0
    else:
        print(f"⛔ Обнаружено ошибок: {errors}. Исправьте их перед запуском.")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
