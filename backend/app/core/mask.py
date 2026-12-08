"""掩码与图像的编解码工具。

约定：掩码是 bool 数组，True = 纸，False = 镂空；
对外传输一律用 PNG data URL（255 = 纸，0 = 镂空）。
"""

from __future__ import annotations

import base64
import io

import numpy as np
from PIL import Image


def _to_bytes(data_url: str) -> bytes:
    if "," in data_url:
        data_url = data_url.split(",", 1)[1]
    return base64.b64decode(data_url)


def decode_image(data_url: str) -> np.ndarray:
    """data URL → RGB uint8 数组。"""
    return np.asarray(Image.open(io.BytesIO(_to_bytes(data_url))).convert("RGB"))


def decode_mask(data_url: str) -> np.ndarray:
    """data URL → bool 掩码（True = 纸）。"""
    return np.asarray(Image.open(io.BytesIO(_to_bytes(data_url))).convert("L")) > 127


def encode_mask(mask: np.ndarray) -> str:
    """bool 掩码 → PNG data URL。"""
    buf = io.BytesIO()
    Image.fromarray(mask.astype(np.uint8) * 255, "L").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def encode_rgba(rgba: np.ndarray) -> str:
    """RGBA uint8 数组 → PNG data URL。"""
    buf = io.BytesIO()
    Image.fromarray(rgba.astype(np.uint8), "RGBA").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    if len(c) != 6:
        return (200, 16, 46)
    return tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def paper_rgba(mask: np.ndarray, color: str = "#c8102e") -> np.ndarray:
    """掩码 → RGBA（纸处为纸色，镂空处透明）。"""
    h, w = mask.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    r, g, b = hex_to_rgb(color)
    rgba[mask] = (r, g, b, 255)
    return rgba


def blank_mask(size: int) -> np.ndarray:
    """全镂空画布。"""
    return np.zeros((size, size), dtype=bool)


def paste_center(src: np.ndarray, size: int) -> np.ndarray:
    """把 src 居中贴到 size×size 的空画布上（不缩放）。"""
    out = blank_mask(size)
    h, w = src.shape
    y0 = max((size - h) // 2, 0)
    x0 = max((size - w) // 2, 0)
    hh, ww = min(h, size - y0), min(w, size - x0)
    out[y0 : y0 + hh, x0 : x0 + ww] = src[:hh, :ww]
    return out
