from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from core.database.session import async_session
from core.database.models import Role, Group
from core.services.user_service import user_service
from core.services.access_service import access_service
from frontend.dependencies import require_auth
from frontend.dependencies import require_web_perm

router = APIRouter(prefix="/profiles", dependencies=[Depends(require_web_perm("web.profiles"))])


@router.get("/")
async def profiles_list(
    request: Request,
    q: str = "",
    platform: str = "",
    role_id: str = "",
):
    users = await user_service.get_all()

    query = q.strip().lower()
    if query:
        users = [
            u for u in users
            if query in (u.username or "").lower() or query in str(u.external_id)
        ]
    if platform in ("tg", "discord"):
        users = [u for u in users if u.platform == platform]
    if role_id.isdigit():
        rid = int(role_id)
        users = [u for u in users if any(r.id == rid for r in u.roles)]

    async with async_session() as session:
        roles = (await session.execute(select(Role).order_by(Role.id))).scalars().all()
        groups = (await session.execute(select(Group).order_by(Group.id))).scalars().all()

    return request.app.state.templates.TemplateResponse(
        "profiles.html",
        {
            "request": request,
            "users": users,
            "all_roles": roles,
            "all_groups": groups,
            "filters": {"q": q, "platform": platform, "role_id": role_id},
        },
    )

@router.post("/create")
async def create_user(
    platform: str = Form(...),
    external_id: int = Form(...),
    username: str = Form(""),
    lang: str = Form("ru"),
    web_login: str = Form(""),
    web_password: str = Form(""),
    role_ids: list[int] = Form(default=[]),
):
    clean_platform = platform if platform in ("tg", "discord") else "tg"
    user = await user_service.get_or_create(
        platform=clean_platform,
        external_id=external_id,
        username=username.strip() or None,
        default_lang=lang,
    )
    if web_login.strip() and web_password.strip():
        await user_service.set_web_credentials(user.id, web_login, web_password)
    if role_ids:
        await access_service.set_user_access(user.id, role_ids, [])
    return RedirectResponse(url="/profiles", status_code=303)

@router.post("/{user_id}/access")
async def update_user_access(
    user_id: int,
    platform: str = Form("tg"),
    external_id: int = Form(...),
    username: str = Form(""),
    web_login: str = Form(""),
    web_password: str = Form(""),
    role_ids: list[int] = Form(default=[]),
    group_ids: list[int] = Form(default=[]),
    lang: str = Form("ru"),
):
    await user_service.update_profile(
        user_id=user_id,
        platform=platform,
        external_id=external_id,
        username=username,
        lang=lang,
        web_login=web_login,
        web_password=web_password,
    )
    await access_service.set_user_access(user_id, role_ids, group_ids)
    return RedirectResponse(url="/profiles", status_code=303)

@router.post("/{user_id}/ban")
async def toggle_user_ban(user_id: int):
    await user_service.toggle_ban(user_id)
    return RedirectResponse(url="/profiles", status_code=303)

@router.post("/{user_id}/delete")
async def delete_user(user_id: int):
    await user_service.delete_user(user_id)
    return RedirectResponse(url="/profiles", status_code=303)
