"""自然语言描述 → 剪纸掩码。"""

from __future__ import annotations

import cv2
import numpy as np

from ..config import CANVAS_SIZE
from ..core.mask import encode_mask
from ..core.stage import Stage
from ..schemas import LayerModel, TextTransformRequest, TransformResponse


class TextTransformStage(Stage):
    name = "transform.text"
    owner = "待认领"
    description = "自然语言描述 → 剪纸掩码（生成模型 / API / 检索，三选一后复用照片流程）"

    def run(self, req: TextTransformRequest) -> TransformResponse:
        # TODO(负责人): 提示词模板 → 生成/检索出图 → 复用 transform.photo 的风格化流程
        raise NotImplementedError

    def stub(self, req: TextTransformRequest) -> TransformResponse:
        """占位：画一个带缺口的圆盘，与提示词内容无关。"""
        size = CANVAS_SIZE
        canvas = np.zeros((size, size), dtype=np.uint8)
        cv2.circle(canvas, (size // 2, size // 2), size // 3, 255, -1)
        cv2.circle(canvas, (size // 2, size // 2), size // 8, 0, -1)
        layer = LayerModel(
            layerId="L0", name="主图层", zDepth=0.0, maskDataUrl=encode_mask(canvas > 127)
        )
        return TransformResponse(layers=[layer], note="占位实现：固定几何图形，未接入生成模型")
