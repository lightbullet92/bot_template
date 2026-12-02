import hashlib
import hmac
import secrets
from sqlalchemy import select, update
from core.database.session import async_session
from core.database.models import User, Role


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, key_hex = stored_hash.split("$", 1)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
        return hmac.compare_digest(dk.hex(), key_hex)
    except Exception:
        return False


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
    async def set_web_credentials(user_id: int, login: str, password: str | None = None):
        """Задает или обновляет логин и пароль для входа в веб-панель."""
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user:
                return
            user.web_login = login.strip() or None
            if password and password.strip():
                user.web_password_hash = hash_password(password.strip())
            await session.commit()

    @staticmethod
    async def authenticate_web(login: str, password: str) -> User | None:
        """Проверяет логин/пароль пользователя из БД и статус бана."""
        async with async_session() as session:
            stmt = select(User).where(User.web_login == login.strip())
            user = (await session.execute(stmt)).scalar_one_or_none()
            if not user or user.is_banned or not user.web_password_hash:
                return None
            if verify_password(password, user.web_password_hash):
                return user
            return None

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

    @staticmethod
    async def delete_user(user_id: int) -> bool:
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user:
                return False
            await session.delete(user)
            await session.commit()
            return True
        
    @staticmethod
    async def update_profile(
        user_id: int,
        platform: str,
        external_id: int,
        username: str,
        lang: str,
        web_login: str,
        web_password: str,
    ) -> bool:
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user:
                return False

            if platform in ("tg", "discord"):
                user.platform = platform
            user.external_id = external_id
            user.username = username.strip() or None
            if lang in ("ru", "en"):
                user.lang = lang

            clean_login = web_login.strip() or None
            if clean_login != user.web_login:
                # Проверяем, не занят ли логин другим пользователем
                if clean_login:
                    exists = (
                        await session.execute(
                            select(User).where(User.web_login == clean_login, User.id != user_id)
                        )
                    ).scalar_one_or_none()
                    if exists:
                        return False
                user.web_login = clean_login

            if web_password and web_password.strip():
                user.web_password_hash = hash_password(web_password.strip())

            await session.commit()
            return True



user_service = UserService()
