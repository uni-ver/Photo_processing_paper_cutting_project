"""总流程编排（无 HTTP 依赖）。

前端是逐阶段调用的；这里提供一条**无界面**的完整链路，
用于冒烟测试、批量跑案例、以及报告里的效率统计。

链路顺序与团队设计一致：
输入 → 变换 → 可制造性分析 → 补桥 → 分层 → 动画帧 → 导出
"""

from __future__ import annotations

import time
from typing import Any

from .registry import call
from ..schemas import (
    AnalyzeRequest,
    AnimateRequest,
    BridgeRequest,
    PngExportRequest,
    PhotoTransformRequest,
    SplitRequest,
    SvgExportRequest,
    TransformParams,
)


def run_pipeline(
    image_data_url: str,
    params: TransformParams | None = None,
    n_layers: int = 4,
    n_frames: int = 6,
) -> dict[str, Any]:
    """跑通全流程，返回每一步的结果与耗时。"""
    params = params or TransformParams()
    steps: list[dict[str, Any]] = []

    def step(name: str, payload: Any) -> Any:
        t0 = time.perf_counter()
        result, stubbed = call(name, payload)
        steps.append(
            {"stage": name, "stubbed": stubbed, "ms": round((time.perf_counter() - t0) * 1000, 1)}
        )
        return result

    transformed = step("transform.photo", PhotoTransformRequest(imageDataUrl=image_data_url, params=params))
    mask = transformed.layers[0].maskDataUrl

    report = step("manufact.analyze", AnalyzeRequest(maskDataUrl=mask))
    bridged = step("manufact.bridge", BridgeRequest(maskDataUrl=mask))
    mask = bridged.maskDataUrl

    split = step("layers.split", SplitRequest(maskDataUrl=mask, nLayers=n_layers))
    frames = step(
        "animate.frames", AnimateRequest(maskDataUrl=mask, nFrames=n_frames, fps=n_frames)
    )
    svg = step("export.svg", SvgExportRequest(maskDataUrl=mask))
    png = step("export.png", PngExportRequest(maskDataUrl=mask))

    return {
        "steps": steps,
        "layers": split.layers,
        "report": bridged.report,
        "frames": frames.frames,
        "svg": svg.svg,
        "png": png.dataUrl,
        "allStubbed": all(s["stubbed"] for s in steps),
    }
