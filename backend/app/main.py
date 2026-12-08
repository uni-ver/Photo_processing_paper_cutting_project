"""FastAPI 入口。

启动：uvicorn app.main:app --reload --port 8000   （在 backend/ 目录下）
文档：http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import CORS_ORIGINS
from .routers import export, health, showcase, transform, workbench

app = FastAPI(title="剪纸工作台 API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(transform.router, prefix="/api/transform")
app.include_router(workbench.router, prefix="/api")
app.include_router(showcase.router, prefix="/api")
app.include_router(export.router, prefix="/api/export")


@app.get("/")
def root() -> dict:
    return {"service": "papercut-api", "docs": "/docs", "health": "/api/health"}
