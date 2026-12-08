"""折叠与对称展开（D_n 群）。"""

from __future__ import annotations

from ..core.mask import decode_mask, encode_mask, paste_center
from ..core.stage import Stage
from ..schemas import FoldUnfoldRequest, FoldUnfoldResponse


class FoldUnfoldStage(Stage):
    name = "fold.unfold"
    owner = "待认领"
    description = "扇区掩码 + 折叠数 n → 按 D_n 群旋转/镜像展开为完整团花"

    def run(self, req: FoldUnfoldRequest) -> FoldUnfoldResponse:
        # TODO(负责人): 扇区 → n 重旋转 + 镜像 → 合并 → 边界缝合
        raise NotImplementedError

    def stub(self, req: FoldUnfoldRequest) -> FoldUnfoldResponse:
        """占位：只把扇区居中贴到画布上，不做任何对称展开。"""
        sector = decode_mask(req.sectorMaskDataUrl)
        full = paste_center(sector, req.size)
        return FoldUnfoldResponse(
            maskDataUrl=encode_mask(full), note=f"占位实现：未做 {req.n} 折对称展开"
        )
