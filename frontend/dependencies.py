from fastapi import Request, HTTPException, status
from core.services.access_service import access_service

WEB_SECTION_ROUTES: list[tuple[str, str]] = [
    ("web.dashboard", "/"),
    ("web.profiles", "/profiles"),
    ("web.access", "/access"),
    ("web.broadcast", "/broadcast"),
    ("web.logs", "/logs"),
    ("web.settings", "/settings"),
]


def is_superadmin(request: Request) -> bool:
    return bool(request.session.get("authenticated") and request.session.get("user_id") is None)


async def check_web_perm(request: Request, feature_key: str) -> bool:
    if not request.session.get("authenticated"):
        return False
    if is_superadmin(request):
        return True
    user_id = request.session.get("user_id")
    if not user_id:
        return False
    return await access_service.has_permission(int(user_id), feature_key)


async def get_first_allowed_url(request: Request) -> str | None:
    """Возвращает URL первого раздела, к которому у пользователя есть доступ."""
    if is_superadmin(request):
        return "/"
    for perm_key, url in WEB_SECTION_ROUTES:
        if await check_web_perm(request, perm_key):
            return url
    return None


def require_auth(request: Request):
    if not request.session.get("authenticated"):
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    return request.session.get("user")


def require_web_perm(feature_key: str):
    """Зависимость FastAPI для защиты роутера по ключу матрицы разрешений."""
    async def dependency(request: Request):
        require_auth(request)
        if not await check_web_perm(request, feature_key):
            # Если нет доступа к текущему разделу, пробуем перенаправить на первый доступный
            fallback = await get_first_allowed_url(request)
            if fallback and fallback != request.url.path:
                raise HTTPException(
                    status_code=status.HTTP_303_SEE_OTHER,
                    headers={"Location": fallback},
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="У вашей учетной записи нет доступа ни к одному разделу панели",
            )
    return dependency
