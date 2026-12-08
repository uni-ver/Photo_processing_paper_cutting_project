"""阶段注册入口。

新增阶段：写一个 Stage 子类 → 在这里 import 并 register。
顺序即 /api/health 中展示的顺序。
"""

from __future__ import annotations

from ..core.registry import register
from .animate import AnimateStage
from .export import PngExportStage, SvgExportStage
from .fold import FoldUnfoldStage
from .layers import SplitStage
from .manufact import AnalyzeStage, BridgeStage
from .transform_glyph import GlyphTransformStage
from .transform_photo import PhotoTransformStage
from .transform_text import TextTransformStage

register(PhotoTransformStage())
register(TextTransformStage())
register(GlyphTransformStage())
register(FoldUnfoldStage())
register(AnalyzeStage())
register(BridgeStage())
register(SplitStage())
register(AnimateStage())
register(SvgExportStage())
register(PngExportStage())
