from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.models import User
from app.core import security, external_auth
from app.schemas.schemas import Token, ExternalTokenLoginRequest, UserOut
from typing import Optional
from app.api.deps import get_current_user

router = APIRouter()

@router.post("/external/token_login", response_model=Token)
async def external_token_login(payload: ExternalTokenLoginRequest, db: Session = Depends(get_db)):
    if not external_auth.EXTERNAL_AUTH_ENABLED:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail={
            "code": "external_auth_disabled",
            "message": "外部认证未启用"
        })

    # 1) 使用後端配置的 clientId/clientSecret 對外部 access_token 做內省
    try:
        claims = await external_auth.introspect_token(payload.external_access_token)
    except external_auth.ExternalAuthError as e:
        msg = str(e)
        code = "external_introspection_not_configured" if "not configured" in msg else "external_introspection_error"
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
            "code": code,
            "message": "外部令牌校验失败",
            "error": msg[:200]
        })

    # 2) active 檢查：如果外部聲明 active=false，直接拒絕
    active = claims.get("active")
    if active is False:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
            "code": "external_token_inactive",
            "message": "外部令牌未激活"
        })

    # 3) Issuer / Audience 校驗（按 .env 配置可選開啟）
    iss = claims.get("iss")
    if external_auth.EXTERNAL_AUTH_ISSUER and iss:
        iss_norm = iss.rstrip('/') if isinstance(iss, str) else iss
        cfg_norm = external_auth.EXTERNAL_AUTH_ISSUER.rstrip('/')
        if iss_norm != cfg_norm:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
                "code": "issuer_mismatch",
                "message": "外部令牌发行方不匹配"
            })

    aud = claims.get("aud")
    audiences = external_auth.EXTERNAL_AUTH_AUDIENCE
    if audiences and aud:
        if isinstance(aud, str):
            ok = aud in audiences
        elif isinstance(aud, (list, tuple)):
            ok = any(a in audiences for a in aud)
        else:
            ok = False
        if not ok:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
                "code": "audience_mismatch",
                "message": "外部令牌受众不匹配"
            })

    # 4) 根據 claims 中的 username/preferred_username/sub 映射本地用戶
    ext_username = claims.get("username") or claims.get("preferred_username") or claims.get("sub")
    if not ext_username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
            "code": "username_claim_missing",
            "message": "外部令牌缺少用户名声明"
        })

    user = db.query(User).filter(User.username == ext_username).first()
    if not user:
        ext_email = claims.get("email") or f"{ext_username}@example.com"
        # 簡單生成一個唯一 oidc_openid
        oidc_sub = claims.get("sub") or f"external:{ext_username}"
        
        user = User(
            username=ext_username,
            nickname=ext_username,
            email=ext_email,
            hashed_password=security.get_password_hash("external_auth"),
            role=0, # 默認普通用戶
            status=1,
            oidc_openid=oidc_sub
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    elif not user.status:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={
            "code": "user_disabled",
            "message": "用户已禁用"
        })

    # 5) 可選：再次利用外部 token 同步 ecosystem / superior
    try:
        info = await external_auth.get_employee_info(payload.external_access_token)
        print(f"DEBUG: get_employee_info result: {info}") # 調試日誌

        dept = external_auth.extract_department_name(info)
        print(f"DEBUG: Extracted department: {dept}")

        if dept and dept != user.ecosystem:
            user.ecosystem = dept
            db.commit()
            db.refresh(user)
        
        sup = external_auth.extract_superior_nickname(info)
        print(f"DEBUG: Extracted superior: {sup}")

        if sup and sup != user.superior:
            user.superior = sup
            db.commit()
            db.refresh(user)
    except Exception as e:
        print(f"DEBUG: Sync employee info failed: {e}")
        pass

    # 6) 最終兌換本地 JWT，發給前端
    access_token = security.create_access_token(subject=user.username)
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/logout")
def logout():
    return {"message": "Successfully logged out"}
