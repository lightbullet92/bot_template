from pydantic_settings import BaseSettings, SettingsConfigDict

class NoProxyConfig(BaseSettings):
    no_proxy: str = "localhost,127.0.0.1"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def hosts(self) -> list[str]:
        return [h.strip() for h in self.no_proxy.split(",") if h.strip()]

    @property
    def as_string(self) -> str:
        return ",".join(self.hosts)
