"""工作台相关：折叠展开、可制造性分析、自动补桥。"""

from __future__ import annotations

from fastapi import APIRouter

from ..core.registry import call
from ..schemas import (
    AnalyzeRequest,
    BridgeRequest,
    BridgeResponse,
    FoldUnfoldRequest,
    FoldUnfoldResponse,
    Report,
)

router = APIRouter(tags=["workbench"])


@router.post("/fold/unfold", response_model=FoldUnfoldResponse)
def fold_unfold(req: FoldUnfoldRequest) -> FoldUnfoldResponse:
    result, stubbed = call("fold.unfold", req)
    result.stubbed = stubbed
    return result


@router.post("/manufact/analyze", response_model=Report)
def analyze(req: AnalyzeRequest) -> Report:
    result, stubbed = call("manufact.analyze", req)
    result.stubbed = stubbed
    return result


@router.post("/manufact/bridge", response_model=BridgeResponse)
def bridge(req: BridgeRequest) -> BridgeResponse:
    result, stubbed = call("manufact.bridge", req)
    result.report.stubbed = stubbed
    return result
