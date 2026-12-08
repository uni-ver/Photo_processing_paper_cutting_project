"""阶段注册表：统一调度 + 占位回退。"""

from __future__ import annotations

from typing import Any

from .stage import Stage

_REGISTRY: dict[str, Stage] = {}


def register(stage: Stage) -> Stage:
    if not stage.name:
        raise ValueError("阶段必须声明 name")
    if stage.name in _REGISTRY:
        raise ValueError(f"阶段重复注册：{stage.name}")
    _REGISTRY[stage.name] = stage
    return stage


def get(name: str) -> Stage:
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        raise KeyError(f"未注册的阶段：{name}") from exc


def call(name: str, payload: Any) -> tuple[Any, bool]:
    """执行阶段。正式实现缺失时回退到占位实现。

    返回 (结果, 是否使用了占位实现)。
    """
    stage = get(name)
    try:
        return stage.run(payload), False
    except NotImplementedError:
        return stage.stub(payload), True


def describe() -> list[dict]:
    """供 /api/health 展示各阶段负责人与完成情况。"""
    return [
        {
            "name": s.name,
            "owner": s.owner,
            "description": s.description,
            "implemented": s.implemented,
        }
        for s in _REGISTRY.values()
    ]
