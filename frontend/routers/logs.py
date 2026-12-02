from datetime import datetime
from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse, RedirectResponse, Response
from core.services.log_service import log_service
from frontend.dependencies import require_auth
from frontend.dependencies import require_web_perm

router = APIRouter(prefix="/logs", dependencies=[Depends(require_web_perm("web.logs"))])

@router.get("/")
async def logs_page(request: Request):
    return request.app.state.templates.TemplateResponse(
        "logs.html",
        {"request": request},
    )


@router.get("/api")
async def logs_api(level: str = ""):
    return JSONResponse({"logs": log_service.get_logs(level=level)})


@router.get("/download")
async def download_logs(level: str = ""):
    content = log_service.export_as_text(level=level)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{level.lower()}" if level else ""
    filename = f"bot_logs{suffix}_{timestamp}.log"

    return Response(
        content=content.encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/clear")
async def clear_logs():
    log_service.clear()
    return RedirectResponse(url="/logs", status_code=303)
