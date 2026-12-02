import importlib.util
from pathlib import Path
from types import ModuleType
from .models import SOURCES_DIR, CustomBotEntry


def load_bot_module(bot_id: str, file_path: Path) -> tuple[ModuleType | None, str | None]:
    """Импортирует .py файл бота и возвращает (модуль, текст_ошибки)."""
    module_name = f"custom_bot_{bot_id.replace('/', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if not spec or not spec.loader:
        return None, "Не удалось создать спецификацию модуля"

    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

    if not hasattr(module, "start") or not hasattr(module, "stop"):
        return None, "В файле отсутствуют обязательные функции start() или stop()"

    return module, None


def scan_bot_directory(existing_bots: dict[str, CustomBotEntry]) -> dict[str, CustomBotEntry]:
    """Сканирует sources/bots/<owner>/<platform>/<file>.py и обновляет реестр."""
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    discovered_ids = set()

    for py_file in SOURCES_DIR.glob("*/*/*.py"):
        if py_file.name.startswith("_"):
            continue

        rel_parts = py_file.relative_to(SOURCES_DIR).parts
        if len(rel_parts) != 3:
            continue

        owner, platform, filename = rel_parts
        bot_id = f"{owner}/{platform}/{py_file.stem}"
        discovered_ids.add(bot_id)

        # Пропускаем уже загруженных без ошибок или запущенных ботов
        if bot_id in existing_bots and (existing_bots[bot_id].is_running or not existing_bots[bot_id].last_error):
            continue

        module, load_error = load_bot_module(bot_id, py_file)
        meta = getattr(module, "BOT_META", {}) if module else {}

        existing_bots[bot_id] = CustomBotEntry(
            bot_id=bot_id,
            owner=owner,
            platform=platform,
            file_name=filename,
            name=meta.get("name", py_file.stem),
            autostart=bool(meta.get("autostart", False)),
            module=module,
            last_error=load_error,
        )

    for old_id in list(existing_bots.keys()):
        if old_id not in discovered_ids and not existing_bots[old_id].is_running:
            del existing_bots[old_id]

    return existing_bots
