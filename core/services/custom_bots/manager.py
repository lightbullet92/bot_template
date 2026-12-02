import asyncio
from pathlib import Path
from .models import CustomBotEntry
from .loader import load_bot_module, scan_bot_directory
from .generator import generate_bot_file


class CustomBotManager:
    def __init__(self):
        self.bots: dict[str, CustomBotEntry] = {}

    def scan(self) -> list[CustomBotEntry]:
        scan_bot_directory(self.bots)
        return list(self.bots.values())

    def get_bot_file_path(self, bot_id: str) -> Path | None:
        from .models import SOURCES_DIR
        base = SOURCES_DIR.resolve()
        target = (SOURCES_DIR / f"{bot_id}.py").resolve()
        if not target.is_relative_to(base) or not target.exists():
            return None
        return target

    def read_bot_code(self, bot_id: str) -> str | None:
        path = self.get_bot_file_path(bot_id)
        return path.read_text(encoding="utf-8") if path else None

    async def save_and_reload_code(self, bot_id: str, code: str) -> bool:
        path = self.get_bot_file_path(bot_id)
        if not path:
            return False
        path.write_text(code, encoding="utf-8")
        await self.reload_bot(bot_id)
        return True

    async def reload_bot(self, bot_id: str):
        self.scan()
        entry = self.bots.get(bot_id)
        path = self.get_bot_file_path(bot_id)
        if not entry or not path:
            return

        was_running = entry.is_running
        if was_running:
            await self.stop_bot(bot_id)

        module, load_error = load_bot_module(bot_id, path)
        meta = getattr(module, "BOT_META", {}) if module else {}

        entry.module = module
        entry.last_error = load_error
        entry.name = meta.get("name", path.stem)
        entry.autostart = bool(meta.get("autostart", False))

        if was_running and module and not load_error:
            await self.start_bot(bot_id)

    def create_bot_file(
        self,
        owner: str,
        platform: str,
        file_slug: str,
        bot_name: str,
        token: str,
        autostart: bool = False,
    ) -> Path:
        created_path = generate_bot_file(
            owner=owner,
            platform=platform,
            file_slug=file_slug,
            bot_name=bot_name,
            token=token,
            autostart=autostart,
        )
        self.scan()
        return created_path

    async def delete_bot(self, bot_id: str) -> bool:
        await self.stop_bot(bot_id)
        path = self.get_bot_file_path(bot_id)
        if path and path.exists():
            path.unlink()
            try:
                path.parent.rmdir()
                path.parent.parent.rmdir()
            except OSError:
                pass
        self.bots.pop(bot_id, None)
        return True

    async def start_autostart_bots(self):
        self.scan()
        for entry in self.bots.values():
            if entry.autostart and entry.module:
                await self.start_bot(entry.bot_id)

    async def _run_safe(self, entry: CustomBotEntry):
        entry.last_error = None
        try:
            await entry.module.start()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            entry.last_error = f"{type(e).__name__}: {e}"

    async def start_bot(self, bot_id: str):
        entry = self.bots.get(bot_id)
        if not entry or entry.is_running or not entry.module:
            return
        entry.task = asyncio.create_task(self._run_safe(entry))
        await asyncio.sleep(0.2)

    async def stop_bot(self, bot_id: str):
        entry = self.bots.get(bot_id)
        if entry and entry.is_running:
            try:
                await asyncio.wait_for(entry.module.stop(), timeout=2.0)
            except asyncio.TimeoutError:
                pass
            except Exception as e:
                entry.last_error = f"Ошибка остановки: {e}"
            finally:
                if entry.task:
                    entry.task.cancel()
                    entry.task = None

    async def stop_all(self):
        running_ids = [bot_id for bot_id, b in self.bots.items() if b.is_running]
        if running_ids:
            await asyncio.gather(*(self.stop_bot(bid) for bid in running_ids), return_exceptions=True)


custom_bot_manager = CustomBotManager()
