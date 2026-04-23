from fastapi import APIRouter
from app.api.endpoints import auth, admin, admin_external, external_user, external, user

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["認證"])
api_router.include_router(admin.router, prefix="/admin", tags=["管理員"])
api_router.include_router(admin_external.router, prefix="/admin", tags=["管理員"])
api_router.include_router(external_user.router, prefix="/user", tags=["用戶"])
api_router.include_router(user.router, prefix="/user", tags=["用戶"])
api_router.include_router(external.router, prefix="/external", tags=["外部系統"])
