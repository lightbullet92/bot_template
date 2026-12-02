from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from config import settings
from core.services.bot_manager import bot_manager
from core.services.custom_bot_manager import custom_bot_manager
from core.services.env_service import update_env
from frontend.dependencies import require_auth

router = APIRouter(dependencies=[Depends(require_auth)])

@router.get("/")
async def dashboard_page(request: Request):
    custom_bots = custom_bot_manager.scan()
    return request.app.state.templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "tg_running": bot_manager.is_tg_running,
            "discord_running": bot_manager.is_discord_running,
            "autostart_tg": bot_manager.autostart_tg,
            "autostart_discord": bot_manager.autostart_discord,
            "custom_bots": custom_bots,
        },
    )

@router.post("/bot/{platform}/{action}")
async def control_bot(platform: str, action: str):
    if platform == "tg":
        await (bot_manager.start_tg() if action == "start" else bot_manager.stop_tg())
    elif platform == "discord":
        await (bot_manager.start_discord() if action == "start" else bot_manager.stop_discord())
    return RedirectResponse(url="/", status_code=303)

@router.post("/autostart")
async def update_autostart(
    autostart_tg: bool = Form(False),
    autostart_discord: bool = Form(False),
):
    bot_manager.autostart_tg = autostart_tg
    bot_manager.autostart_discord = autostart_discord
    settings.web.autostart_tg = autostart_tg
    settings.web.autostart_discord = autostart_discord

    update_env({
        "AUTOSTART_TG": autostart_tg,
        "AUTOSTART_DISCORD": autostart_discord,
    })
    return RedirectResponse(url="/", status_code=303)

@router.post("/custom-bot/create")
async def create_custom_bot(
    owner: str = Form(...),
    platform: str = Form(...),
    file_slug: str = Form(...),
    bot_name: str = Form(...),
    token: str = Form(...),
    autostart: bool = Form(False),
):
    try:
        custom_bot_manager.create_bot_file(
            owner=owner,
            platform=platform,
            file_slug=file_slug,
            bot_name=bot_name,
            token=token,
            autostart=autostart,
        )
    except FileExistsError:
        pass
    return RedirectResponse(url="/", status_code=303)

@router.post("/custom-bot/{action}")
async def control_custom_bot(action: str, bot_id: str = Form(...)):
    if action == "start":
        await custom_bot_manager.start_bot(bot_id)
    elif action == "stop":
        await custom_bot_manager.stop_bot(bot_id)
    elif action == "reload":
        await custom_bot_manager.reload_bot(bot_id)
    return RedirectResponse(url="/", status_code=303)

@router.get("/custom-bot/edit")
async def edit_custom_bot_page(request: Request, bot_id: str):
    custom_bot_manager.scan()
    entry = custom_bot_manager.bots.get(bot_id)
    code = custom_bot_manager.read_bot_code(bot_id)

    if not entry or code is None:
        return RedirectResponse(url="/", status_code=303)

    return request.app.state.templates.TemplateResponse(
        "bot_editor.html",
        {
            "request": request,
            "bot": entry,
            "code": code,
            "saved": request.query_params.get("saved") == "1",
        },
    )

@router.post("/custom-bot/edit")
async def save_custom_bot_code(bot_id: str = Form(...), code: str = Form(...)):
    await custom_bot_manager.save_and_reload_code(bot_id, code)
    return RedirectResponse(url=f"/custom-bot/edit?bot_id={bot_id}&saved=1", status_code=303)

@router.post("/custom-bot/delete")
async def delete_custom_bot(bot_id: str = Form(...)):
    await custom_bot_manager.delete_bot(bot_id)
    return RedirectResponse(url="/", status_code=303)
