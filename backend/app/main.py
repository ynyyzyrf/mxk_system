from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.api_v1 import api_router
from app.core.database import engine, Base
from app.models import models # 確保模型被導入，否則 create_all 無效
import traceback
import logging
import os
from sqlalchemy import inspect, text

# 配置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="模型庫系統 API", version="2.0")

# --- 自動建表 ---
@app.on_event("startup")
def startup_event():
    logger.info("Checking and creating database tables...")
    try:
        # 這會創建所有繼承自 Base 的模型對應的表
        # 如果表已存在，它會自動跳過，不會覆蓋數據
        Base.metadata.create_all(bind=engine)
        insp = inspect(engine)
        if insp.has_table("sys_user"):
            cols = {c.get("name") for c in insp.get_columns("sys_user")}
            if "level" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE sys_user ADD COLUMN level VARCHAR(10) NULL"))
            if "omeuser_id" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE sys_user ADD COLUMN omeuser_id VARCHAR(64) NULL"))

        with engine.begin() as conn:
            for stmt in [
                "CREATE INDEX idx_sys_task_target_user_create_time ON sys_task(target_user_id, create_time)",
                "CREATE INDEX idx_sys_task_assign_user_create_time ON sys_task(assign_user_id, create_time)",
                "CREATE INDEX idx_sys_task_template_create_time ON sys_task(template_id, create_time)",
                "CREATE INDEX idx_sys_user_create_time ON sys_user(create_time)",
                "CREATE INDEX idx_sys_form_data_task_user ON sys_form_data(task_id, user_id)",
            ]:
                try:
                    conn.execute(text(stmt))
                except Exception:
                    pass
        logger.info("Database tables verified/created successfully.")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        # 在生產環境中，數據庫連接失敗可能需要重試或報警
        pass

# 確保 uploads 目錄存在
if not os.path.exists("uploads"):
    os.makedirs("uploads")

# 靜態文件服務
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_msg = f"Global exception: {str(exc)}\n{traceback.format_exc()}"
    logger.error(error_msg)
    # 寫入文件以便調試，使用 try-except 包裹以防寫入失敗
    try:
        with open("backend_error.log", "a", encoding="utf-8") as f:
            f.write(error_msg + "\n")
    except:
        pass
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error", "msg": str(exc)},
    )

# 配置 CORS
def _parse_cors_origins(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]

cors_origins_env = (os.getenv("CORS_ORIGINS") or "").strip()
cors_origins = _parse_cors_origins(cors_origins_env) if cors_origins_env else ["*"]
cors_allow_credentials = cors_origins != ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

app.include_router(api_router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "Welcome to Model Library System API"}
