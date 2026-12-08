"""导出：SVG 切割稿 / PNG 海报。"""

from __future__ import annotations

from fastapi import APIRouter

from ..core.registry import call
from ..schemas import (
    PngExportRequest,
    PngExportResponse,
    SvgExportRequest,
    SvgExportResponse,
)

router = APIRouter(tags=["export"])


@router.post("/svg", response_model=SvgExportResponse)
def export_svg(req: SvgExportRequest) -> SvgExportResponse:
    result, stubbed = call("export.svg", req)
    result.stubbed = stubbed
    return result


@router.post("/png", response_model=PngExportResponse)
def export_png(req: PngExportRequest) -> PngExportResponse:
    result, stubbed = call("export.png", req)
    result.stubbed = stubbed
    return result
