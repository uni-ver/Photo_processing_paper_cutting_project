"""导出：SVG 矢量切割稿 / PNG 海报。"""

from __future__ import annotations

import cv2
import numpy as np

from ..core.mask import decode_mask, encode_rgba, paper_rgba
from ..core.stage import Stage
from ..schemas import (
    PngExportRequest,
    PngExportResponse,
    SvgExportRequest,
    SvgExportResponse,
)


class SvgExportStage(Stage):
    name = "export.svg"
    owner = "待认领"
    description = "掩码 → 轮廓追踪 → 贝塞尔拟合 → 带物理尺寸的 SVG 切割稿"

    def run(self, req: SvgExportRequest) -> SvgExportResponse:
        # TODO(负责人): 手写轮廓追踪 + Douglas-Peucker + 贝塞尔拟合 → evenodd 填充路径
        raise NotImplementedError

    def stub(self, req: SvgExportRequest) -> SvgExportResponse:
        """占位：只输出一个外框矩形和说明文字，不含任何轮廓。"""
        mask = decode_mask(req.maskDataUrl)
        h, w = mask.shape
        mm_w, mm_h = w / req.pxPerMm, h / req.pxPerMm
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{mm_w:.1f}mm" height="{mm_h:.1f}mm" '
            f'viewBox="0 0 {w} {h}">\n'
            f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" '
            f'stroke="{req.paperColor}" stroke-width="1"/>\n'
            f'  <text x="{w / 2}" y="{h / 2}" text-anchor="middle" font-size="20" fill="#888">'
            f"占位 SVG：尚未矢量化</text>\n"
            f"</svg>\n"
        )
        return SvgExportResponse(svg=svg, filename="papercut.svg", note="占位实现：未做矢量化")


class PngExportStage(Stage):
    name = "export.png"
    owner = "待认领"
    description = "掩码 → 红纸纤维底纹 + 投影 + 题字印章的高清 PNG"

    def run(self, req: PngExportRequest) -> PngExportResponse:
        # TODO(负责人): 宣纸纹理合成 + 厚度投影 + 边缘高光 + 印章
        raise NotImplementedError

    def stub(self, req: PngExportRequest) -> PngExportResponse:
        """占位：纯色纸面 + 透明镂空，无纹理无投影。"""
        mask = decode_mask(req.maskDataUrl)
        rgba = paper_rgba(mask, req.paperColor)
        if req.scale != 1:
            rgba = cv2.resize(
                rgba, None, fx=req.scale, fy=req.scale, interpolation=cv2.INTER_NEAREST
            )
        return PngExportResponse(
            dataUrl=encode_rgba(rgba),
            filename="papercut.png",
            note="占位实现：纯色纸面，无纹理与投影",
        )
