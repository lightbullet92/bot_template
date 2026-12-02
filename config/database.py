from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    db_type: Literal["sqlite", "mariadb"] = "sqlite"
    sqlite_path: str = "data/bot.sqlite3"
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_pass: str = ""
    db_name: str = "bot_db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def url(self) -> str:
        if self.db_type == "mariadb":
            return f"mysql+aiomysql://{self.db_user}:{self.db_pass}@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        return f"sqlite+aiosqlite:///{self.sqlite_path}"
