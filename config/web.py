from pydantic_settings import BaseSettings, SettingsConfigDict


class WebConfig(BaseSettings):
    web_host: str = "127.0.0.1"
    web_port: int = 8000
    web_secret_key: str = "super_secret_key"
    admin_user: str = "admin"
    admin_pass: str = "admin"
    autostart_tg: bool = False
    autostart_discord: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
