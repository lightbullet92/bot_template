from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from core.services.access_service import access_service, FEATURES
from frontend.dependencies import require_auth
from frontend.dependencies import require_web_perm

router = APIRouter(prefix="/access", dependencies=[Depends(require_web_perm("web.access"))])

@router.get("/")
async def access_page(request: Request):
    roles, groups, active_set = await access_service.get_matrix_data()
    return request.app.state.templates.TemplateResponse(
        "access.html",
        {
            "request": request,
            "roles": roles,
            "groups": groups,
            "features": FEATURES,
            "active_set": active_set,
        }
    )

@router.post("/roles/create")
async def create_role(name: str = Form(...), description: str = Form("")):
    await access_service.create_role(name, description)
    return RedirectResponse(url="/access", status_code=303)

@router.post("/groups/create")
async def create_group(name: str = Form(...), description: str = Form("")):
    await access_service.create_group(name, description)
    return RedirectResponse(url="/access", status_code=303)

@router.post("/matrix")
async def save_matrix(perms: list[str] = Form(default=[])):
    await access_service.save_matrix(perms)
    return RedirectResponse(url="/access", status_code=303)

@router.post("/roles/{role_id}/delete")
async def delete_role(role_id: int):
    await access_service.delete_role(role_id)
    return RedirectResponse(url="/access", status_code=303)


@router.post("/groups/{group_id}/delete")
async def delete_group(group_id: int):
    await access_service.delete_group(group_id)
    return RedirectResponse(url="/access", status_code=303)
