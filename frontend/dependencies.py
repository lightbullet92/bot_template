from fastapi import Request, HTTPException, status

def require_auth(request: Request):
    if not request.session.get("authenticated"):
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"}
        )
    return request.session.get("user")

def get_ui_lang(request: Request) -> str:
    return request.session.get("lang", "ru")
