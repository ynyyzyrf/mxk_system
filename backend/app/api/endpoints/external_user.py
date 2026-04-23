from fastapi import APIRouter, Header, HTTPException, Request, status
from app.core import external_auth

router = APIRouter()


@router.get("/employee-info")
async def employee_info(request: Request, authorization: str | None = Header(default=None)):
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
            "code": "missing_external_token",
            "message": "缺少外部 Bearer Token"
        })

    extra_headers: dict[str, str] = {}
    for name in ("language", "accept-language", "tenant-id", "platform"):
        v = request.headers.get(name)
        if v:
            extra_headers[name] = v

    info = await external_auth.get_employee_info(token, extra_headers=extra_headers)
    return info
