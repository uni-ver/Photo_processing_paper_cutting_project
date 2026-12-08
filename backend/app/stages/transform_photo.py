"""照片 → 剪纸掩码。"""

from __future__ import annotations

import cv2

from ..config import CANVAS_SIZE
from ..core.mask import decode_image, encode_mask
from ..core.stage import Stage
from ..schemas import LayerModel, PhotoTransformRequest, TransformResponse


class PhotoTransformStage(Stage):
    name = "transform.photo"
    owner = "待认领"
    description = "照片 → 剪纸二值掩码（主体分割 + 剪影/线稿风格化 + 镂空）"

    def run(self, req: PhotoTransformRequest) -> TransformResponse:
        # TODO(负责人): 分割 → 风格化 → 镂空 → 输出对可制造性友好的掩码
        raise NotImplementedError

    def stub(self, req: PhotoTransformRequest) -> TransformResponse:
        """占位：灰度均值阈值。仅为打通流程，不具备任何剪纸语义。"""
        gray = cv2.cvtColor(decode_image(req.imageDataUrl), cv2.COLOR_RGB2GRAY)
        small = cv2.resize(gray, (CANVAS_SIZE, CANVAS_SIZE), interpolation=cv2.INTER_AREA)
        mask = small > small.mean()
        layer = LayerModel(layerId="L0", name="主图层", zDepth=0.0, maskDataUrl=encode_mask(mask))
        return TransformResponse(layers=[layer], note="占位实现：灰度均值阈值")
