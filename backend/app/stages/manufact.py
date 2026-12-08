"""可制造性：连通域 / 孤岛 / 最小线宽 / 自动补桥。

正式实现要求**手写**连通域标记（two-pass 或 BFS）与骨架化，
不得直接调用 cv2.connectedComponents / skimage.skeletonize。
占位实现可以调用库函数，仅用于打通流程。
"""

from __future__ import annotations

import cv2
import numpy as np

from ..core.mask import decode_mask, encode_mask
from ..core.stage import Stage
from ..schemas import AnalyzeRequest, BridgeRequest, BridgeResponse, Region, Report


def _components(mask: np.ndarray) -> tuple[int, list[Region]]:
    """占位用的连通域统计（库函数）。返回 (纸分量数, 除最大分量外的区域列表)。"""
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    comps = [stats[i] for i in range(1, n)]
    if not comps:
        return 0, []
    comps.sort(key=lambda s: s[cv2.CC_STAT_AREA], reverse=True)
    islands = [
        Region(x=int(s[cv2.CC_STAT_LEFT]), y=int(s[cv2.CC_STAT_TOP]),
               w=int(s[cv2.CC_STAT_WIDTH]), h=int(s[cv2.CC_STAT_HEIGHT]),
               area=int(s[cv2.CC_STAT_AREA]))
        for s in comps[1:]
    ]
    return len(comps), islands


class AnalyzeStage(Stage):
    name = "manufact.analyze"
    owner = "待认领"
    description = "可制造性分析：连通分量、孤岛、最小线宽、风险热力图、可剪性评分"

    def run(self, req: AnalyzeRequest) -> Report:
        # TODO(负责人): 手写连通域 + 骨架/距离变换求线宽 + 孤岛判定 + 风险图 + 评分
        raise NotImplementedError

    def stub(self, req: AnalyzeRequest) -> Report:
        mask = decode_mask(req.maskDataUrl)
        n, islands = _components(mask)
        return Report(
            nComponents=n,
            islands=islands,
            minWidthPx=0.0,
            riskMapDataUrl=None,
            score=0.0,
            note="占位实现：仅用库函数统计连通分量，未做线宽与风险图",
        )


class BridgeStage(Stage):
    name = "manufact.bridge"
    owner = "待认领"
    description = "自动补桥：在断开的纸分量之间求最小代价路径并加宽到最小线宽"

    def run(self, req: BridgeRequest) -> BridgeResponse:
        # TODO(负责人): 候选区域图搜索（Dijkstra/A*）→ 代价函数 → 迭代补桥
        raise NotImplementedError

    def stub(self, req: BridgeRequest) -> BridgeResponse:
        """占位：原样返回掩码，不添加任何桥。"""
        mask = decode_mask(req.maskDataUrl)
        n, islands = _components(mask)
        report = Report(
            nComponents=n,
            islands=islands,
            note="占位实现：未补桥，掩码原样返回",
        )
        return BridgeResponse(maskDataUrl=encode_mask(mask), report=report)
