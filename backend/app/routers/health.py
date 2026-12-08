from __future__ import annotations

from fastapi import APIRouter

from ..core.registry import describe

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """返回各阶段的负责人与实现状态，便于团队看板与联调。"""
    stages = describe()
    return {
        "status": "ok",
        "stages": stages,
        "implemented": sum(1 for s in stages if s["implemented"]),
        "total": len(stages),
    }
