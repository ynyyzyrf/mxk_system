from typing import Generator
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core import security
from app.models.models import User

bearer_scheme = HTTPBearer(auto_error=True)

def get_current_user(
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
    token = credentials.credentials
    # 處理 UI 預覽模式 (Vibe Demo Fallback)
    if token == "vibe_demo_token":
        return User(
            user_id=1,
            username="MAG.H",
            nickname="MAG.H (Demo)",
            role=1,
            status=1
        )

    username_or_id = security.verify_token(token)
    if not username_or_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
    
    # 嘗試通過 username 查詢
    user = db.query(User).filter(User.username == username_or_id).first()
    
    # 如果找不到，嘗試通過 user_id 查詢 (兼容舊數據)
    if not user and str(username_or_id).isdigit():
        user = db.query(User).filter(User.user_id == int(username_or_id)).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.status:
        raise HTTPException(status_code=400, detail="Inactive user")
    return user

def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges",
        )
    return current_user
