import asyncio
from dataclasses import dataclass
from sqlalchemy import select, delete

from core.database.session import async_session
from core.database.models import User, BroadcastTarget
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

    @staticmethod
    async def get_targets() -> list[BroadcastTarget]:
        async with async_session() as session:
            res = await session.execute(select(BroadcastTarget).order_by(BroadcastTarget.id))
            return list(res.scalars().all())

    @staticmethod
    async def add_target(platform: str, chat_id: int, title: str):
        clean_plat = platform if platform in ("tg", "discord") else "tg"
        async with async_session() as session:
            session.add(BroadcastTarget(
                platform=clean_plat,
                chat_id=chat_id,
                title=title.strip() or str(chat_id),
            ))
            await session.commit()

    @staticmethod
    async def delete_target(target_id: int):
        async with async_session() as session:
            await session.execute(delete(BroadcastTarget).where(BroadcastTarget.id == target_id))
            await session.commit()

    async def get_recipients(
        self,
        platform: str = "",
        role_id: int | None = None,
        group_id: int | None = None,
        lang: str = "",
    ) -> list[User]:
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

    @staticmethod
    def _parse_chat_ids(raw_chats: str) -> list[tuple[str, int]]:
        targets: list[tuple[str, int]] = []
        for item in raw_chats.split(","):
            part = item.strip()
            if not part:
                continue
            if ":" in part:
                plat, val = part.split(":", 1)
                plat = plat.strip().lower()
                val = val.strip()
                if plat in ("tg", "discord") and val.lstrip("-").isdigit():
                    targets.append((plat, int(val)))
            elif part.lstrip("-").isdigit():
                num = int(part)
                plat = "tg" if num < 0 else "discord"
                targets.append((plat, num))
        return targets

    async def start_broadcast(
        self,
        text: str,
        platform: str = "",
        role_id: int | None = None,
        group_id: int | None = None,
        lang: str = "",
        saved_target_ids: list[int] | None = None,
        raw_chats: str = "",
        only_chats: bool = False,
    ) -> bool:
        if self.status.is_running or not text.strip():
            return False

        recipients = [] if only_chats else await self.get_recipients(platform, role_id, group_id, lang)

        # Собираем сохраненные в БД чаты + введенные вручную (без дубликатов)
        chat_set: set[tuple[str, int]] = set(self._parse_chat_ids(raw_chats))
        if saved_target_ids:
            async with async_session() as session:
                res = await session.execute(
                    select(BroadcastTarget).where(BroadcastTarget.id.in_(saved_target_ids))
                )
                for t in res.scalars().all():
                    chat_set.add((t.platform, t.chat_id))

        chat_targets = list(chat_set)

        self.status = BroadcastStatus(
            is_running=True,
            total=len(recipients) + len(chat_targets),
            sent=0,
            failed=0,
            last_summary=None,
        )
        self._task = asyncio.create_task(self._worker(recipients, chat_targets, text.strip()))
        return True

    async def _worker(self, recipients: list[User], chat_targets: list[tuple[str, int]], text: str):
        try:
            for user in recipients:
                ok = await self._send_to_user(user, text)
                if ok:
                    self.status.sent += 1
                else:
                    self.status.failed += 1
                await asyncio.sleep(0.05)

            for plat, chat_id in chat_targets:
                ok = await self._send_to_chat(plat, chat_id, text)
                if ok:
                    self.status.sent += 1
                else:
                    self.status.failed += 1
                await asyncio.sleep(0.05)
        finally:
            self.status.is_running = False
            self.status.last_summary = (
                f"Рассылка завершена. Доставлено: {self.status.sent} из {self.status.total} "
                f"(ошибок: {self.status.failed})."
            )

    @staticmethod
    async def _send_to_user(user: User, text: str) -> bool:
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
            print(f"[Broadcast] Ошибка отправки ЛС {user.platform}:{user.external_id} -> {e}")
            return False
        return False

    @staticmethod
    async def _send_to_chat(platform: str, chat_id: int, text: str) -> bool:
        try:
            if platform == "tg":
                if not tg_runner.bot:
                    return False
                await tg_runner.bot.send_message(chat_id=chat_id, text=text)
                return True

            if platform == "discord":
                if not discord_runner.bot or discord_runner.bot.is_closed():
                    return False
                channel = discord_runner.bot.get_channel(chat_id)
                if channel is None:
                    channel = await discord_runner.bot.fetch_channel(chat_id)
                await channel.send(text)
                return True
        except Exception as e:
            print(f"[Broadcast] Ошибка отправки в группу/канал {platform}:{chat_id} -> {e}")
            return False
        return False


broadcast_service = BroadcastService()
