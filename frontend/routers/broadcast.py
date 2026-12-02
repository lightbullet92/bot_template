from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from core.database.session import async_session
from core.database.models import Role, Group
from core.services.broadcast_service import broadcast_service
from core.services.bot_manager import bot_manager
from frontend.dependencies import require_web_perm

router = APIRouter(prefix="/broadcast", dependencies=[Depends(require_web_perm("web.broadcast"))])


@router.get("/")
async def broadcast_page(request: Request):
    async with async_session() as session:
        roles = (await session.execute(select(Role).order_by(Role.id))).scalars().all()
        groups = (await session.execute(select(Group).order_by(Group.id))).scalars().all()
    targets = await broadcast_service.get_targets()

    return request.app.state.templates.TemplateResponse(
        "broadcast.html",
        {
            "request": request,
            "roles": roles,
            "groups": groups,
            "targets": targets,
            "status": broadcast_service.status,
            "tg_running": bot_manager.is_tg_running,
            "discord_running": bot_manager.is_discord_running,
        },
    )


@router.post("/targets/add")
async def add_broadcast_target(
    platform: str = Form(...),
    chat_id: int = Form(...),
    title: str = Form(...),
):
    await broadcast_service.add_target(platform=platform, chat_id=chat_id, title=title)
    return RedirectResponse(url="/broadcast", status_code=303)


@router.post("/targets/{target_id}/delete")
async def delete_broadcast_target(target_id: int):
    await broadcast_service.delete_target(target_id)
    return RedirectResponse(url="/broadcast", status_code=303)


@router.post("/send")
async def send_broadcast(
    text: str = Form(...),
    platform: str = Form(""),
    role_id: str = Form(""),
    group_id: str = Form(""),
    lang: str = Form(""),
    target_ids: list[int] = Form(default=[]),
    raw_chats: str = Form(""),
    only_chats: bool = Form(False),
):
    r_id = int(role_id) if role_id.isdigit() else None
    g_id = int(group_id) if group_id.isdigit() else None

    await broadcast_service.start_broadcast(
        text=text,
        platform=platform,
        role_id=r_id,
        group_id=g_id,
        lang=lang,
        saved_target_ids=target_ids,
        raw_chats=raw_chats,
        only_chats=only_chats,
    )
    return RedirectResponse(url="/broadcast", status_code=303)
