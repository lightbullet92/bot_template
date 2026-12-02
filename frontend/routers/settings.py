import getpass
import os
from pathlib import Path
from string import Template
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse, Response

from config import settings
from core.services.env_service import update_env
from frontend.dependencies import require_web_perm

router = APIRouter(prefix="/settings", dependencies=[Depends(require_web_perm("web.settings"))])

SERVICE_TEMPLATE_PATH = Path("core/templates/systemd.service.tpl")


@router.get("/")
async def settings_page(request: Request):
    return request.app.state.templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "cfg": settings,
            "saved": request.query_params.get("saved") == "1",
        },
    )


@router.post("/")
async def save_settings(
    tg_bot_token: str = Form(""),
    discord_bot_token: str = Form(""),
    use_proxy: bool = Form(False),
    proxy_url: str = Form(""),
    proxy_user: str = Form(""),
    proxy_password: str = Form(""),
    no_proxy: str = Form("localhost,127.0.0.1"),
):
    settings.proxy.use_proxy = use_proxy
    settings.proxy.proxy_url = proxy_url.strip() or None
    settings.proxy.proxy_user = proxy_user.strip() or None
    settings.noproxy.no_proxy = no_proxy.strip() or "localhost,127.0.0.1"

    os.environ["NO_PROXY"] = settings.noproxy.as_string
    os.environ["no_proxy"] = settings.noproxy.as_string

    env_updates = {
        "USE_PROXY": use_proxy,
        "PROXY_URL": settings.proxy.proxy_url or "",
        "PROXY_USER": settings.proxy.proxy_user or "",
        "NO_PROXY": settings.noproxy.as_string,
    }

    if proxy_password.strip():
        settings.proxy.proxy_password = proxy_password.strip()
        env_updates["PROXY_PASSWORD"] = settings.proxy.proxy_password

    if tg_bot_token.strip():
        settings.api.tg_bot_token = tg_bot_token.strip()
        env_updates["TG_BOT_TOKEN"] = settings.api.tg_bot_token

    if discord_bot_token.strip():
        settings.api.discord_bot_token = discord_bot_token.strip()
        env_updates["DISCORD_BOT_TOKEN"] = settings.api.discord_bot_token

    update_env(env_updates)
    return RedirectResponse(url="/settings?saved=1", status_code=303)


@router.post("/generate-service")
async def generate_systemd_service(
    service_name: str = Form("bot_project"),
    system_user: str = Form(""),
):
    work_dir = Path.cwd().resolve()
    user = system_user.strip() or getpass.getuser()
    clean_name = "".join(c for c in service_name if c.isalnum() or c in ("-", "_")) or "bot_project"

    raw_tpl = SERVICE_TEMPLATE_PATH.read_text(encoding="utf-8")
    content = Template(raw_tpl).safe_substitute(
        description=f"Unified Telegram & Discord Bot Service ({clean_name})",
        user=user,
        work_dir=str(work_dir),
        no_proxy=settings.noproxy.as_string,
    )

    Path(f"{clean_name}.service").write_text(content, encoding="utf-8")

    return Response(
        content=content.encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{clean_name}.service"'},
    )
