"""多层拆分（3D 纸雕灯箱用）。"""

from __future__ import annotations

import cv2
import numpy as np

from ..core.mask import decode_mask, encode_mask
from ..core.stage import Stage
from ..schemas import LayerModel, SplitRequest, SplitResponse


class SplitStage(Stage):
    name = "layers.split"
    owner = "待认领"
    description = "掩码 → N 层（前景/中景/背景），供 3D 灯箱分层渲染"

    def run(self, req: SplitRequest) -> SplitResponse:
        # TODO(负责人): 深度估计（Depth Anything V2 等）→ 按深度分 N 层 → 每层独立镂空
        raise NotImplementedError

    def stub(self, req: SplitRequest) -> SplitResponse:
        """占位：按"到纸边缘的距离"分带，冒充深度分层。"""
        mask = decode_mask(req.maskDataUrl)
        dist = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
        dmax = float(dist.max()) or 1.0
        layers: list[LayerModel] = []
        for k in range(req.nLayers):
            lo = dmax * k / req.nLayers
            hi = dmax * (k + 1) / req.nLayers
            band = mask & (dist > lo) & (dist <= hi)
            layers.append(
                LayerModel(
                    layerId=f"L{k}",
                    name=f"第 {k + 1} 层",
                    zDepth=float(k),
                    maskDataUrl=encode_mask(band),
                )
            )
        return SplitResponse(layers=layers, note="占位实现：按边缘距离分带，未使用深度估计")
