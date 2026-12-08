"""汉字/字母 → 剪纸掩码（姓名、福字、祝福语）。"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..config import CANVAS_SIZE
from ..core.mask import encode_mask
from ..core.stage import Stage
from ..schemas import GlyphTransformRequest, LayerModel, TransformResponse

# 占位实现用的系统字体（正式实现需要自行处理字形轮廓）
_FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # 旧版 Pillow 不支持 size 参数
        return ImageFont.load_default()


class GlyphTransformStage(Stage):
    name = "transform.glyph"
    owner = "待认领"
    description = "汉字/字母 → 剪纸掩码（字形轮廓 + 笔画加粗 + 断笔连接）"

    def run(self, req: GlyphTransformRequest) -> TransformResponse:
        # TODO(负责人): 字体轮廓 → 笔画加粗 → 连通性修复 → 掩码
        raise NotImplementedError

    def stub(self, req: GlyphTransformRequest) -> TransformResponse:
        """占位：直接用系统字体排版，未做加粗与断笔连接。"""
        size = CANVAS_SIZE
        text = (req.text or "福").strip()
        img = Image.new("L", (size, size), 0)
        draw = ImageDraw.Draw(img)
        font_size = max(32, size // max(len(text), 1))
        draw.text((size // 2, size // 2), text, fill=255, font=_load_font(font_size), anchor="mm")
        layer = LayerModel(
            layerId="L0",
            name="主图层",
            zDepth=0.0,
            maskDataUrl=encode_mask(np.asarray(img) > 127),
        )
        return TransformResponse(layers=[layer], note="占位实现：系统字体排版，未做笔画加粗与连接")
