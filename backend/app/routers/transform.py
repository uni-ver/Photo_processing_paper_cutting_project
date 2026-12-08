"""输入 → 变换：照片 / 自然语言 / 汉字。"""

from __future__ import annotations

from fastapi import APIRouter

from ..core.registry import call
from ..schemas import (
    GlyphTransformRequest,
    PhotoTransformRequest,
    TextTransformRequest,
    TransformResponse,
)

router = APIRouter(tags=["transform"])


@router.post("/photo", response_model=TransformResponse)
def transform_photo(req: PhotoTransformRequest) -> TransformResponse:
    result, stubbed = call("transform.photo", req)
    result.stubbed = stubbed
    return result


@router.post("/text", response_model=TransformResponse)
def transform_text(req: TextTransformRequest) -> TransformResponse:
    result, stubbed = call("transform.text", req)
    result.stubbed = stubbed
    return result


@router.post("/glyph", response_model=TransformResponse)
def transform_glyph(req: GlyphTransformRequest) -> TransformResponse:
    result, stubbed = call("transform.glyph", req)
    result.stubbed = stubbed
    return result
