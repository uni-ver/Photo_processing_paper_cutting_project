"""循环动画帧生成（图钉锁定 + 摆动目标点 + 三角网格插值）。"""

from __future__ import annotations

import cv2
import numpy as np

from ..core.mask import decode_mask, encode_mask
from ..core.stage import Stage
from ..schemas import AnimateRequest, AnimateResponse


class AnimateStage(Stage):
    name = "animate.frames"
    owner = "待认领"
    description = "掩码 + 图钉/摆动点 → 4~6 帧三角网格插值变形 → 循环帧序列"

    def run(self, req: AnimateRequest) -> AnimateResponse:
        # TODO(负责人): 三角剖分 → 图钉固定、目标点按相位摆动 → 逐帧仿射变形 → 二值重采样
        raise NotImplementedError

    def stub(self, req: AnimateRequest) -> AnimateResponse:
        """占位：整幅图绕中心做小幅往复旋转，与图钉/摆动点无关。"""
        mask = decode_mask(req.maskDataUrl).astype(np.uint8) * 255
        h, w = mask.shape
        frames: list[str] = []
        for i in range(req.nFrames):
            angle = 6.0 * np.sin(2 * np.pi * i / req.nFrames)
            m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
            warped = cv2.warpAffine(mask, m, (w, h), flags=cv2.INTER_NEAREST)
            frames.append(encode_mask(warped > 127))
        return AnimateResponse(
            frames=frames, fps=req.fps, note="占位实现：整体往复旋转，未做网格插值"
        )
