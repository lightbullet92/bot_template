from sqlalchemy import select, update
from core.database.session import async_session
from core.database.models import User, Role


class UserService:
    @staticmethod
    async def get_or_create(
        platform: str,
        external_id: int,
        username: str | None = None,
        default_lang: str = "ru",
    ) -> User:
        async with async_session() as session:
            stmt = select(User).where(
                User.platform == platform,
                User.external_id == external_id,
            )
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()

            if user is None:
                user = User(
                    platform=platform,
                    external_id=external_id,
                    username=username,
                    lang=default_lang if default_lang in ("ru", "en") else "ru",
                )
                # Назначаем базовую роль 'user', если она создана в БД
                default_role = (
                    await session.execute(select(Role).where(Role.name == "user"))
                ).scalar_one_or_none()
                if default_role:
                    user.roles.append(default_role)

                session.add(user)
                await session.commit()
                await session.refresh(user)
            elif username and user.username != username:
                user.username = username
                await session.commit()

            return user

    @staticmethod
    async def set_language(platform: str, external_id: int, lang: str) -> bool:
        if lang not in ("ru", "en"):
            return False
        async with async_session() as session:
            stmt = (
                update(User)
                .where(User.platform == platform, User.external_id == external_id)
                .values(lang=lang)
            )
            result = await session.execute(stmt)
            await session.commit()
            return result.rowcount > 0

    @staticmethod
    async def set_language_by_id(user_id: int, lang: str) -> bool:
        if lang not in ("ru", "en"):
            return False
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user:
                return False
            user.lang = lang
            await session.commit()
            return True

    @staticmethod
    async def toggle_ban(user_id: int) -> bool | None:
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user:
                return None
            user.is_banned = not user.is_banned
            await session.commit()
            return user.is_banned

    @staticmethod
    async def get_all() -> list[User]:
        async with async_session() as session:
            result = await session.execute(select(User).order_by(User.id.desc()))
            return list(result.scalars().all())


user_service = UserService()
