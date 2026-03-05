from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.models import User
from app.core import security, external_auth
from app.core.integrations import IntegrationError, normalize_account_user, pick_best_account_user, search_account_users
from app.schemas.schemas import Token, ExternalTokenLoginRequest, RefreshTokenRequest, UserOut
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

    account_id: Optional[str] = None
    display_name: str = str(ext_username)
    try:
        res = await search_account_users(keyword=str(ext_username), skip=0, limit=20, access_token=payload.external_access_token)
        items = res.get("items") or []
        chosen = pick_best_account_user(str(ext_username), items) if items else None
        if chosen:
            norm = normalize_account_user(chosen)
            account_id = (norm.get("userId") or "").strip() or None
            display_name = (norm.get("userName") or "").strip() or display_name
    except IntegrationError:
        pass
    except Exception:
        pass

    desired_username = display_name or str(ext_username)
    user = None
    if account_id:
        user = db.query(User).filter(User.omeuser_id == account_id).first()
        if not user:
            legacy = db.query(User).filter(User.username == account_id).first()
            if legacy:
                legacy.omeuser_id = account_id
                if legacy.username == account_id:
                    if not db.query(User).filter(User.username == desired_username).first():
                        legacy.username = desired_username
                if desired_username and not legacy.nickname:
                    legacy.nickname = desired_username
                db.commit()
                db.refresh(legacy)
                user = legacy
    if not user:
        user = db.query(User).filter(User.username == desired_username).first()
        if user and account_id and not (getattr(user, "omeuser_id", None) or "").strip():
            user.omeuser_id = account_id
            db.commit()
            db.refresh(user)

    if not user:
        ext_email = claims.get("email") or f"{ext_username}@example.com"
        if ext_email and "@" not in str(ext_email):
            ext_email = f"{ext_username}@example.com"
        # 簡單生成一個唯一 oidc_openid
        oidc_sub = claims.get("sub") or f"external:{ext_username}"
        
        user = User(
            username=desired_username,
            omeuser_id=account_id,
            nickname=desired_username,
            email=ext_email,
            hashed_password=security.get_password_hash("external_auth"),
            role=0, # 默認普通用戶
            status=1,
            oidc_openid=oidc_sub
        )
        db.add(user)
        try:
            db.commit()
            db.refresh(user)
        except IntegrityError:
            db.rollback()
            existing = None
            if account_id:
                existing = db.query(User).filter(User.omeuser_id == account_id).first()
            if not existing:
                existing = db.query(User).filter(or_(User.username == desired_username, User.oidc_openid == oidc_sub)).first()
            if not existing:
                raise
            user = existing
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
    refresh_token = security.create_refresh_token(subject=user.username)
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

@router.post("/refresh", response_model=Token)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    username = security.verify_refresh_token(payload.refresh_token)
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={
            "code": "invalid_refresh_token",
            "message": "refresh_token 无效或已过期"
        })

    user = db.query(User).filter(User.username == username).first()
    if not user and str(username).isdigit():
        user = db.query(User).filter(User.user_id == int(username)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={
            "code": "user_not_found",
            "message": "用户不存在"
        })
    if not user.status:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={
            "code": "user_disabled",
            "message": "用户已禁用"
        })

    access_token = security.create_access_token(subject=user.username)
    new_refresh_token = security.create_refresh_token(subject=user.username)
    return {"access_token": access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}

@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/logout")
def logout():
    return {"message": "Successfully logged out"}
