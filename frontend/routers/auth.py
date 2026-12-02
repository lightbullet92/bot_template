from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
from config import settings

router = APIRouter()

@router.get("/login")
async def login_page(request: Request):
    if request.session.get("authenticated"):
        return RedirectResponse(url="/", status_code=303)
    return request.app.state.templates.TemplateResponse(
        "login.html", {"request": request, "error": False}
    )

@router.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    if username == settings.web.admin_user and password == settings.web.admin_pass:
        request.session["authenticated"] = True
        request.session["user"] = username
        return RedirectResponse(url="/", status_code=303)
    return request.app.state.templates.TemplateResponse(
        "login.html", {"request": request, "error": True}
    )

@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)

@router.get("/lang/{lang_code}")
async def switch_lang(request: Request, lang_code: str):
    if lang_code in ("ru", "en"):
        request.session["lang"] = lang_code
    referer = request.headers.get("referer", "/")
    return RedirectResponse(url=referer, status_code=303)
