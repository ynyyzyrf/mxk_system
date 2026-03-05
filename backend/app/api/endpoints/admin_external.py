from fastapi import APIRouter, HTTPException, Request

import httpx

from app.core.integrations import IntegrationError, normalize_account_user, search_account_users

router = APIRouter()


@router.get("/account/users")
async def get_account_users(request: Request, keyword: str, skip: int = 0, limit: int = 100):
    try:
        authz = request.headers.get("authorization") or request.headers.get("Authorization")
        if not authz:
            raise HTTPException(status_code=401, detail="Missing Authorization header")
        res = await search_account_users(keyword=keyword, skip=skip, limit=limit, access_token=authz)
        items = [normalize_account_user(it) for it in (res.get("items") or [])]
        return {"items": items, "total": int(res.get("total") or len(items))}
    except IntegrationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
