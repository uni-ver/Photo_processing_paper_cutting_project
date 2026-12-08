"""流水线阶段基类。

每个阶段模块提供一个 Stage 子类，并在 stages/__init__.py 中注册。

约定
----
- ``run()``  正式实现。**未实现时保持 raise NotImplementedError**，
  路由层会自动回退到 ``stub()``，保证总流程始终可跑通。
- ``stub()`` 占位实现。必须能返回结构合法的结果，用于打通流程与联调。
- ``implemented`` 实现完成后置 True，``GET /api/health`` 会据此展示进度。

新增阶段的步骤见 docs/数据契约与扩展指南.md。
"""

from __future__ import annotations

from typing import Any


class Stage:
    name: str = ""
    owner: str = "待认领"
    description: str = ""
    implemented: bool = False

    def run(self, payload: Any) -> Any:
        raise NotImplementedError(
            f"[{self.name}] 正式实现尚未完成（负责人：{self.owner}）"
        )

    def stub(self, payload: Any) -> Any:
        raise NotImplementedError(f"[{self.name}] 缺少占位实现")
