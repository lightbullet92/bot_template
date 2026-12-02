from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from core.database.session import async_session
from core.database.models import Role, Group
from core.services.broadcast_service import broadcast_service
from core.services.bot_manager import bot_manager
from frontend.dependencies import require_auth
from frontend.dependencies import require_web_perm

router = APIRouter(prefix="/broadcast", dependencies=[Depends(require_web_perm("web.broadcast"))])

@router.get("/")
async def broadcast_page(request: Request):
    async with async_session() as session:
        roles = (await session.execute(select(Role).order_by(Role.id))).scalars().all()
        groups = (await session.execute(select(Group).order_by(Group.id))).scalars().all()

    return request.app.state.templates.TemplateResponse(
        "broadcast.html",
        {
            "request": request,
            "roles": roles,
            "groups": groups,
            "status": broadcast_service.status,
            "tg_running": bot_manager.is_tg_running,
            "discord_running": bot_manager.is_discord_running,
        },
    )


@router.post("/send")
async def send_broadcast(
    text: str = Form(...),
    platform: str = Form(""),
    role_id: str = Form(""),
    group_id: str = Form(""),
    lang: str = Form(""),
):
    r_id = int(role_id) if role_id.isdigit() else None
    g_id = int(group_id) if group_id.isdigit() else None

    await broadcast_service.start_broadcast(
        text=text,
        platform=platform,
        role_id=r_id,
        group_id=g_id,
        lang=lang,
    )
    return RedirectResponse(url="/broadcast", status_code=303)
