from pydantic_settings import BaseSettings, SettingsConfigDict
from .api import ApiConfig
from .database import DatabaseConfig
from .proxy import ProxyConfig
from .noproxy import NoProxyConfig
from .web import WebConfig

class Settings(BaseSettings):
    api: ApiConfig = ApiConfig()
    db: DatabaseConfig = DatabaseConfig()
    proxy: ProxyConfig = ProxyConfig()
    noproxy: NoProxyConfig = NoProxyConfig()
    web: WebConfig = WebConfig()

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
