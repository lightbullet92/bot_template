from sqlalchemy import select, delete
from core.database.session import async_session
from core.database.models import User, Role, Group, PermissionRule

# Реестр всех функций и модулей для отображения в матрице
FEATURES: dict[str, str] = {
    # Команды и модули ботов
    "cmd.start": "web.features.cmd_start",
    "cmd.faq": "web.features.cmd_faq",
    "cmd.lang": "web.features.cmd_lang",
    "module.admin": "web.features.module_admin",
    # Разделы веб-панели
    "web.dashboard": "web.features.web_dashboard",
    "web.system_bots": "web.features.web_system_bots",
    "web.profiles": "web.features.web_profiles",
    "web.access": "web.features.web_access",
    "web.broadcast": "web.features.web_broadcast",
    "web.logs": "web.features.web_logs",
    "web.settings": "web.features.web_settings",
}


class AccessService:
    @staticmethod
    async def init_defaults():
        """Создает базовую роль 'user' и разрешает ей базовые команды при первом старте."""
        async with async_session() as session:
            res = await session.execute(select(Role).where(Role.name == "user"))
            role = res.scalar_one_or_none()
            if not role:
                role = Role(name="user", description="Базовая роль по умолчанию")
                session.add(role)
                await session.flush()
                for feat in ("cmd.start", "cmd.faq", "cmd.lang"):
                    session.add(PermissionRule(subject_type="role", subject_id=role.id, feature_key=feat))
                await session.commit()

    @staticmethod
    async def has_permission(user_id: int, feature_key: str) -> bool:
        """Проверяет, есть ли у пользователя доступ к функции через его роли или группы."""
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user or user.is_banned:
                return False

            role_ids = [r.id for r in user.roles]
            group_ids = [g.id for g in user.groups]

            if not role_ids and not group_ids:
                return False

            stmt = select(PermissionRule).where(
                PermissionRule.feature_key == feature_key,
                (
                    ((PermissionRule.subject_type == "role") & (PermissionRule.subject_id.in_(role_ids))) |
                    ((PermissionRule.subject_type == "group") & (PermissionRule.subject_id.in_(group_ids)))
                )
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none() is not None

    @staticmethod
    async def create_role(name: str, description: str = ""):
        async with async_session() as session:
            session.add(Role(name=name.strip(), description=description.strip()))
            await session.commit()

    @staticmethod
    async def create_group(name: str, description: str = ""):
        async with async_session() as session:
            session.add(Group(name=name.strip(), description=description.strip()))
            await session.commit()

    @staticmethod
    async def get_matrix_data():
        """Возвращает роли, группы и множество активных ключей '(type, id, feature)' для шаблона."""
        async with async_session() as session:
            roles = (await session.execute(select(Role))).scalars().all()
            groups = (await session.execute(select(Group))).scalars().all()
            rules = (await session.execute(select(PermissionRule))).scalars().all()
            active_set = {(r.subject_type, r.subject_id, r.feature_key) for r in rules}
            return roles, groups, active_set

    @staticmethod
    async def save_matrix(selected_keys: list[str]):
        """Полностью перезаписывает матрицу разрешений из чекбоксов формы."""
        async with async_session() as session:
            await session.execute(delete(PermissionRule))
            for item in selected_keys:
                # Формат значения чекбокса: "role:1:cmd.faq"
                sub_type, sub_id, feat_key = item.split(":", 2)
                session.add(PermissionRule(
                    subject_type=sub_type,
                    subject_id=int(sub_id),
                    feature_key=feat_key
                ))
            await session.commit()

    @staticmethod
    async def set_user_access(user_id: int, role_ids: list[int], group_ids: list[int]):
        """Назначает пользователю выбранные роли и группы."""
        async with async_session() as session:
            user = await session.get(User, user_id)
            if not user:
                return
            roles = (await session.execute(select(Role).where(Role.id.in_(role_ids)))).scalars().all()
            groups = (await session.execute(select(Group).where(Group.id.in_(group_ids)))).scalars().all()
            user.roles = list(roles)
            user.groups = list(groups)
            await session.commit()

    @staticmethod
    async def delete_role(role_id: int):
        async with async_session() as session:
            role = await session.get(Role, role_id)
            if role and role.name != "user":  # Защищаем базовую роль 'user' от случайного удаления
                await session.execute(
                    delete(PermissionRule).where(
                        PermissionRule.subject_type == "role",
                        PermissionRule.subject_id == role_id,
                    )
                )
                await session.delete(role)
                await session.commit()

    @staticmethod
    async def delete_group(group_id: int):
        async with async_session() as session:
            group = await session.get(Group, group_id)
            if group:
                await session.execute(
                    delete(PermissionRule).where(
                        PermissionRule.subject_type == "group",
                        PermissionRule.subject_id == group_id,
                    )
                )
                await session.delete(group)
                await session.commit()


access_service = AccessService()
