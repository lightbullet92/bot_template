from datetime import datetime
from sqlalchemy import BigInteger, String, DateTime, Boolean, ForeignKey, Table, Column, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

# Связи Пользователь <-> Роли и Пользователь <-> Группы
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

user_groups = Table(
    "user_groups",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("group_id", ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True),
)

class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)

class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)

class PermissionRule(Base):
    """Матрица разрешений: связывает роль или группу с ключом функции."""
    __tablename__ = "permission_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    subject_type: Mapped[str] = mapped_column(String(10))  # 'role' или 'group'
    subject_id: Mapped[int] = mapped_column(index=True)
    feature_key: Mapped[str] = mapped_column(String(100), index=True)  # напр. 'cmd.faq'

    __table_args__ = (
        UniqueConstraint("subject_type", "subject_id", "feature_key", name="uq_perm_rule"),
    )

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(20), index=True)
    external_id: Mapped[int] = mapped_column(BigInteger, index=True)
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lang: Mapped[str] = mapped_column(String(5), default="ru")
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Поля для входа в веб-панель (если заданы)
    web_login: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True, index=True)
    web_password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    roles: Mapped[list[Role]] = relationship(secondary=user_roles, lazy="selectin")
    groups: Mapped[list[Group]] = relationship(secondary=user_groups, lazy="selectin")

class BroadcastTarget(Base):
    __tablename__ = "broadcast_targets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(20))       # 'tg' или 'discord'
    chat_id: Mapped[int] = mapped_column(BigInteger)        # ID группы/канала
    title: Mapped[str] = mapped_column(String(100))         # Понятное название (напр. "Основной чат")
