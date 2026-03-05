from datetime import datetime, timedelta
from typing import Any, Union, Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
import os

# 配置
SECRET_KEY = os.getenv("JWT_SECRET") or os.getenv("SECRET_KEY") or "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 2)))
REFRESH_TOKEN_EXPIRE_MINUTES = int(os.getenv("REFRESH_TOKEN_EXPIRE_MINUTES", str(60 * 24 * 30)))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    if len(password) > 72:
        password = password[:72]
    return pwd_context.hash(password)

def _create_token(subject: Union[str, Any], token_type: str, expires_delta: timedelta) -> str:
    expire = datetime.utcnow() + expires_delta
    to_encode = {"exp": expire, "sub": str(subject), "type": token_type}
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    if expires_delta:
        delta = expires_delta
    else:
        delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return _create_token(subject=subject, token_type="access", expires_delta=delta)

def create_refresh_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    if expires_delta:
        delta = expires_delta
    else:
        delta = timedelta(minutes=REFRESH_TOKEN_EXPIRE_MINUTES)
    return _create_token(subject=subject, token_type="refresh", expires_delta=delta)

def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None

def verify_token(token: str) -> Optional[str]:
    # 為了方便 UI 預覽，如果使用預覽 Token 則返回一個虛擬用戶 ID
    if token == "vibe_demo_token":
        return "1" # 假設管理員 ID 為 1
    decoded_token = decode_token(token)
    if not decoded_token:
        return None
    token_type = decoded_token.get("type")
    if token_type and token_type != "access":
        return None
    return decoded_token.get("sub")

def verify_refresh_token(token: str) -> Optional[str]:
    decoded_token = decode_token(token)
    if not decoded_token:
        return None
    if decoded_token.get("type") != "refresh":
        return None
    return decoded_token.get("sub")
