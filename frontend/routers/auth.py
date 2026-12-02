from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
from config import settings
from core.i18n import i18n
from core.services.user_service import user_service
from frontend.dependencies import get_first_allowed_url

router = APIRouter()


@router.get("/lang/{lang_code}")
async def switch_lang(request: Request, lang_code: str):
    i18n.load()
    if lang_code in ("ru", "en"):
        request.session["lang"] = lang_code
    referer = request.headers.get("referer", "/")
    return RedirectResponse(url=referer, status_code=303)


@router.get("/login")
async def login_page(request: Request):
    if request.session.get("authenticated"):
        target = await get_first_allowed_url(request)
        if target:
            return RedirectResponse(url=target, status_code=303)
        request.session.clear()

    return request.app.state.templates.TemplateResponse(
        "login.html", {"request": request, "error": False}
    )


@router.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    # 1. Проверка суперадмина из .env
    if username == settings.web.admin_user and password == settings.web.admin_pass:
        request.session["authenticated"] = True
        request.session["user"] = username
        request.session["user_id"] = None
        return RedirectResponse(url="/", status_code=303)

    # 2. Проверка пользователя из БД
    db_user = await user_service.authenticate_web(username, password)
    if db_user:
        request.session["authenticated"] = True
        request.session["user"] = db_user.web_login
        request.session["user_id"] = db_user.id
        request.session["lang"] = db_user.lang

        target = await get_first_allowed_url(request)
        if target:
            return RedirectResponse(url=target, status_code=303)

        # Если у пользователя нет ни одного web-разрешения в матрице
        request.session.clear()

    return request.app.state.templates.TemplateResponse(
        "login.html", {"request": request, "error": True}
    )


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)
