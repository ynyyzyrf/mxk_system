import httpx
import os
from typing import Optional, Dict, Any

# 從環境變量讀取配置
EXTERNAL_AUTH_ENABLED = os.getenv("EXTERNAL_AUTH_ENABLED", "false").lower() == "true"
EXTERNAL_AUTH_ISSUER = os.getenv("EXTERNAL_AUTH_ISSUER")
EXTERNAL_AUTH_CLIENT_ID = os.getenv("EXTERNAL_AUTH_CLIENT_ID")
EXTERNAL_AUTH_CLIENT_SECRET = os.getenv("EXTERNAL_AUTH_CLIENT_SECRET")
EXTERNAL_AUTH_INTROSPECTION_URL = os.getenv("EXTERNAL_AUTH_INTROSPECTION_URL")
EXTERNAL_EMPLOYEE_INFO_URL = os.getenv("EXTERNAL_EMPLOYEE_INFO_URL")
EXTERNAL_AUTH_AUDIENCE = os.getenv("EXTERNAL_AUTH_AUDIENCE")

class ExternalAuthError(Exception):
    pass

async def introspect_token(token: str) -> Dict[str, Any]:
    """
    對外部 Access Token 進行內省校驗
    """
    if not EXTERNAL_AUTH_ENABLED:
        raise ExternalAuthError("External auth is not enabled")

    url = EXTERNAL_AUTH_INTROSPECTION_URL
    if not url and EXTERNAL_AUTH_ISSUER:
        url = f"{EXTERNAL_AUTH_ISSUER.rstrip('/')}/connect/introspect"
    
    if not url:
        raise ExternalAuthError("Introspection URL not configured")

    async with httpx.AsyncClient() as client:
        try:
            data = {
                "token": token,
                "client_id": EXTERNAL_AUTH_CLIENT_ID,
                "client_secret": EXTERNAL_AUTH_CLIENT_SECRET
            }
            response = await client.post(url, data=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise ExternalAuthError(f"Introspection failed: {e.response.text}")
        except Exception as e:
            raise ExternalAuthError(f"Introspection error: {str(e)}")

async def get_employee_info(token: str, extra_headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    獲取外部員工信息
    """
    url = EXTERNAL_EMPLOYEE_INFO_URL
    if not url:
        return {}

    timeout = httpx.Timeout(5.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            headers = {"Authorization": f"Bearer {token}"}
            if extra_headers:
                for k, v in extra_headers.items():
                    if v is not None and str(v).strip():
                        headers[str(k)] = str(v)
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                return response.json()
            return {}
        except Exception:
            return {}

def extract_department_name(info: Dict[str, Any]) -> Optional[str]:
    """
    從員工信息中提取部門名稱
    兼容返回結構為 { "data": { ... } } 的情況
    """
    data = info.get("data") if isinstance(info.get("data"), dict) else info
    # 優先使用 department_name，其次嘗試 department
    return data.get("department_name") or data.get("department")

def extract_superior_nickname(info: Dict[str, Any]) -> Optional[str]:
    """
    從員工信息中提取上級名稱
    兼容返回結構為 { "data": { ... } } 的情況
    """
    data = info.get("data") if isinstance(info.get("data"), dict) else info
    # 優先使用 supervisor_nickname，其次嘗試 superior
    return data.get("supervisor_nickname") or data.get("superior")
