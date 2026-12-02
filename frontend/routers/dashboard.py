from fastapi import APIRouter, Request, Depends, Form, HTTPException, status
from fastapi.responses import RedirectResponse
from config import settings
from core.services.bot_manager import bot_manager
from core.services.custom_bot_manager import custom_bot_manager
from core.services.env_service import update_env
from frontend.dependencies import require_web_perm

router = APIRouter(dependencies=[Depends(require_web_perm("web.dashboard"))])


def _can_manage_custom_bot(request: Request, bot_id: str) -> bool:
    if request.state.is_superadmin or "web.system_bots" in request.state.perms:
        return True
    current_user = request.session.get("user", "")
    return bot_id.startswith(f"{current_user}/")


@router.get("/")
async def dashboard_page(request: Request):
    all_custom = custom_bot_manager.scan()
    can_sys = request.state.is_superadmin or "web.system_bots" in request.state.perms
    current_user = request.session.get("user", "")

    visible_custom = all_custom if can_sys else [b for b in all_custom if b.owner == current_user]

    return request.app.state.templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "tg_running": bot_manager.is_tg_running,
            "discord_running": bot_manager.is_discord_running,
            "autostart_tg": bot_manager.autostart_tg,
            "autostart_discord": bot_manager.autostart_discord,
            "custom_bots": visible_custom,
            "can_manage_system": can_sys,
            "current_owner": current_user,
        },
    )


@router.post("/bot/{platform}/{action}")
async def control_bot(request: Request, platform: str, action: str):
    if "web.system_bots" not in request.state.perms:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    if platform == "tg":
        await (bot_manager.start_tg() if action == "start" else bot_manager.stop_tg())
    elif platform == "discord":
        await (bot_manager.start_discord() if action == "start" else bot_manager.stop_discord())
    return RedirectResponse(url="/", status_code=303)


@router.post("/autostart")
async def update_autostart(
    request: Request,
    autostart_tg: bool = Form(False),
    autostart_discord: bool = Form(False),
):
    if "web.system_bots" not in request.state.perms:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    bot_manager.autostart_tg = autostart_tg
    bot_manager.autostart_discord = autostart_discord
    settings.web.autostart_tg = autostart_tg
    settings.web.autostart_discord = autostart_discord
    update_env({"AUTOSTART_TG": autostart_tg, "AUTOSTART_DISCORD": autostart_discord})
    return RedirectResponse(url="/", status_code=303)


# --- Конкретные маршруты пользовательских ботов (строго ДО /{action}) ---

@router.post("/custom-bot/create")
async def create_custom_bot(
    request: Request,
    owner: str = Form(...),
    platform: str = Form(...),
    file_slug: str = Form(...),
    bot_name: str = Form(...),
    token: str = Form(...),
    autostart: bool = Form(False),
):
    can_sys = request.state.is_superadmin or "web.system_bots" in request.state.perms
    target_owner = owner if can_sys else request.session.get("user", "User")
    try:
        custom_bot_manager.create_bot_file(
            owner=target_owner,
            platform=platform,
            file_slug=file_slug,
            bot_name=bot_name,
            token=token,
            autostart=autostart,
        )
    except FileExistsError:
        pass
    return RedirectResponse(url="/", status_code=303)


@router.get("/custom-bot/edit")
async def edit_custom_bot_page(request: Request, bot_id: str):
    if not _can_manage_custom_bot(request, bot_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    custom_bot_manager.scan()
    entry = custom_bot_manager.bots.get(bot_id)
    code = custom_bot_manager.read_bot_code(bot_id)
    if not entry or code is None:
        return RedirectResponse(url="/", status_code=303)
    return request.app.state.templates.TemplateResponse(
        "bot_editor.html",
        {"request": request, "bot": entry, "code": code, "saved": request.query_params.get("saved") == "1"},
    )


@router.post("/custom-bot/edit")
async def save_custom_bot_code(request: Request, bot_id: str = Form(...), code: str = Form(...)):
    if not _can_manage_custom_bot(request, bot_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    await custom_bot_manager.save_and_reload_code(bot_id, code)
    return RedirectResponse(url=f"/custom-bot/edit?bot_id={bot_id}&saved=1", status_code=303)


@router.post("/custom-bot/delete")
async def delete_custom_bot(request: Request, bot_id: str = Form(...)):
    if not _can_manage_custom_bot(request, bot_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    await custom_bot_manager.delete_bot(bot_id)
    return RedirectResponse(url="/", status_code=303)


# --- Универсальный маршрут действий (start / stop / reload) ---

@router.post("/custom-bot/{action}")
async def control_custom_bot(request: Request, action: str, bot_id: str = Form(...)):
    if not _can_manage_custom_bot(request, bot_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    if action == "start":
        await custom_bot_manager.start_bot(bot_id)
    elif action == "stop":
        await custom_bot_manager.stop_bot(bot_id)
    elif action == "reload":
        await custom_bot_manager.reload_bot(bot_id)
    return RedirectResponse(url="/", status_code=303)
