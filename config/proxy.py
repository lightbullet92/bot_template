from urllib.parse import quote, urlsplit, urlunsplit
from pydantic_settings import BaseSettings, SettingsConfigDict


class ProxyConfig(BaseSettings):
    use_proxy: bool = False
    proxy_url: str | None = None
    proxy_user: str | None = None
    proxy_password: str | None = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def full_url(self) -> str | None:
        if not self.use_proxy or not self.proxy_url:
            return None

        raw = self.proxy_url.strip()
        if not self.proxy_user:
            return raw

        parts = urlsplit(raw)
        user_enc = quote(self.proxy_user, safe="")
        pass_enc = quote(self.proxy_password or "", safe="")
        auth = f"{user_enc}:{pass_enc}@" if self.proxy_password else f"{user_enc}@"

        host_port = parts.netloc.split("@")[-1]
        return urlunsplit((parts.scheme, f"{auth}{host_port}", parts.path, parts.query, parts.fragment))
