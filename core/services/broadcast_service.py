import asyncio
from dataclasses import dataclass
from sqlalchemy import select

from core.database.session import async_session
from core.database.models import User
from bots.telegram.bot import tg_runner
from bots.discord.bot import discord_runner


@dataclass
class BroadcastStatus:
    is_running: bool = False
    total: int = 0
    sent: int = 0
    failed: int = 0
    last_summary: str | None = None


class BroadcastService:
    def __init__(self):
        self.status = BroadcastStatus()
        self._task: asyncio.Task | None = None

    async def get_recipients(
        self,
        platform: str = "",
        role_id: int | None = None,
        group_id: int | None = None,
        lang: str = "",
    ) -> list[User]:
        """Подбирает активных (не забаненных) пользователей по заданным фильтрам."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.is_banned.is_(False)))
            users = list(result.scalars().all())

        if platform in ("tg", "discord"):
            users = [u for u in users if u.platform == platform]
        if lang in ("ru", "en"):
            users = [u for u in users if u.lang == lang]
        if role_id:
            users = [u for u in users if any(r.id == role_id for r in u.roles)]
        if group_id:
            users = [u for u in users if any(g.id == group_id for g in u.groups)]

        return users

    async def start_broadcast(
        self,
        text: str,
        platform: str = "",
        role_id: int | None = None,
        group_id: int | None = None,
        lang: str = "",
    ) -> bool:
        if self.status.is_running or not text.strip():
            return False

        recipients = await self.get_recipients(platform, role_id, group_id, lang)
        self.status = BroadcastStatus(
            is_running=True,
            total=len(recipients),
            sent=0,
            failed=0,
            last_summary=None,
        )
        self._task = asyncio.create_task(self._worker(recipients, text.strip()))
        return True

    async def _worker(self, recipients: list[User], text: str):
        try:
            for user in recipients:
                ok = await self._send_single(user, text)
                if ok:
                    self.status.sent += 1
                else:
                    self.status.failed += 1
                await asyncio.sleep(0.05)  # Защита от rate-limit Telegram/Discord
        finally:
            self.status.is_running = False
            self.status.last_summary = (
                f"Рассылка завершена. Доставлено: {self.status.sent} из {self.status.total} "
                f"(ошибок: {self.status.failed})."
            )

    @staticmethod
    async def _send_single(user: User, text: str) -> bool:
        try:
            if user.platform == "tg":
                if not tg_runner.bot:
                    return False
                await tg_runner.bot.send_message(chat_id=user.external_id, text=text)
                return True

            if user.platform == "discord":
                if not discord_runner.bot or discord_runner.bot.is_closed():
                    return False
                dc_user = discord_runner.bot.get_user(user.external_id)
                if dc_user is None:
                    dc_user = await discord_runner.bot.fetch_user(user.external_id)
                await dc_user.send(text)
                return True
        except Exception as e:
            print(f"[Broadcast] Ошибка отправки {user.platform}:{user.external_id} -> {e}")
            return False
        return False


broadcast_service = BroadcastService()
