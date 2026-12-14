from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import engine, Base
from routers import auth_router, tarea_router, ai_router
from app.domains.career import models as career_models  # 确保模型被注册到 Base.metadata
from app.domains.career.router import router as career_router

app = FastAPI(title="WorkingBetter AI API", version="2.0.0")

# 配置跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载核心业务路由
app.include_router(auth_router.router)
app.include_router(tarea_router.router)
app.include_router(ai_router.router)

# 挂载 Domain v2 路由并自动创建新表
app.include_router(career_router)
Base.metadata.create_all(bind=engine)
