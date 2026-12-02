from pydantic_settings import BaseSettings, SettingsConfigDict

class ApiConfig(BaseSettings):
    tg_bot_token: str = ""
    discord_bot_token: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
