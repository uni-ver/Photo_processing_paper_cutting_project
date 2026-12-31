"""Artistic single-character / short-text paper-cutting engine.

Pure OpenCV + NumPy + Pillow algorithms covering:
1. Cross-platform calligraphy font discovery and cmap-checked fallback.
2. Smooth elliptical stroke thickening & relief (阳刻) / intaglio (阴刻) carving.
3. Distance-transform + ridge + local structure-tensor inner stroke carving
   (double-hook hollow, oriented crescent/willow slits, safe pearl dots).
4. Traditional decorative frames (square, circle, diamond doufang, lotus petal,
   scalloped sawtooth) fused with breathing-halo lattice backgrounds (ice-crack,
   diamond lattice, radial rays).
5. Prim's MST shortest-bridge connectivity repair guaranteeing a single cuttable
   component whenever ``glyphConnect`` is enabled.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import io
import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from fontTools.ttLib import TTFont, TTLibError
from PIL import Image, ImageDraw, ImageFont

from ..core.connectivity import components


@dataclass(frozen=True)
class FontPreset:
    id: str
    label: str
    hint: str
    candidates: tuple[str, ...]
    bundled: bool = False


BACKEND_DIR = Path(__file__).resolve().parents[2]
BUNDLED_FONTS_DIR = BACKEND_DIR / "assets" / "fonts"
CUSTOM_FONTS_DIR = BACKEND_DIR / ".cache" / "custom_fonts"
ALLOWED_CUSTOM_FONT_SUFFIXES = frozenset({".ttf", ".otf", ".ttc"})
MAX_CUSTOM_FONT_BYTES = 25 * 1024 * 1024  # 25 MB

FONT_PRESETS: tuple[FontPreset, ...] = (
    FontPreset(
        id="kaiti",
        label="楷体（文楷）",
        hint="内置开源 · 端庄手写",
        bundled=True,
        candidates=(
            str(BUNDLED_FONTS_DIR / "WenKai-Medium-subset.ttf"),
            "C:/Windows/Fonts/STKAITI.TTF",
            "C:/Windows/Fonts/simkai.ttf",
            "/System/Library/Fonts/Supplemental/Kaiti.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/usr/share/fonts/truetype/arphic/ukai.ttc",
        ),
    ),
    FontPreset(
        id="maobi",
        label="毛笔楷书",
        hint="内置开源 · 马善政书法",
        bundled=True,
        candidates=(
            str(BUNDLED_FONTS_DIR / "MaShanZheng-Regular-subset.ttf"),
        ),
    ),
    FontPreset(
        id="xingkai",
        label="行书书法",
        hint="内置开源 · 志莽行书",
        bundled=True,
        candidates=(
            str(BUNDLED_FONTS_DIR / "ZhiMangXing-Regular-subset.ttf"),
        ),
    ),
    FontPreset(
        id="songti",
        label="典雅宋体",
        hint="内置开源 · 小薇刻本",
        bundled=True,
        candidates=(
            str(BUNDLED_FONTS_DIR / "ZCOOLXiaoWei-Regular-subset.ttf"),
            "C:/Windows/Fonts/NotoSerifSC-VF.ttf",
            "C:/Windows/Fonts/STSONG.TTF",
            "C:/Windows/Fonts/simsun.ttc",
            "/System/Library/Fonts/Supplemental/Songti.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        ),
    ),
    FontPreset(
        id="default",
        label="思源黑体",
        hint="内置开源 · 全字库兜底",
        bundled=True,
        candidates=(
            str(BUNDLED_FONTS_DIR / "NotoSansSC.ttf"),
            "C:/Windows/Fonts/NotoSansSC-VF.ttf",
            "/System/Library/Fonts/PingFang.ttc",
            "C:/Windows/Fonts/msyh.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ),
    ),
    FontPreset(
        id="lishu",
        label="隶书",
        hint="系统字体 · 古朴汉风",
        bundled=False,
        candidates=(
            "C:/Windows/Fonts/SIMLI.TTF",
            "C:/Windows/Fonts/STLITI.TTF",
            "C:/Windows/Fonts/STXINWEI.TTF",
        ),
    ),
    FontPreset(
        id="fangsong",
        label="仿宋",
        hint="系统字体 · 纤秀隽永",
        bundled=False,
        candidates=(
            "C:/Windows/Fonts/STFANGSO.TTF",
            "C:/Windows/Fonts/simfang.ttf",
            "/System/Library/Fonts/Supplemental/STFangsong.ttf",
        ),
    ),
    FontPreset(
        id="xinwei",
        label="华文新魏",
        hint="系统字体 · 雄浑碑刻",
        bundled=False,
        candidates=(
            "C:/Windows/Fonts/STXINWEI.TTF",
        ),
    ),
)

FONT_PRESET_MAP: dict[str, FontPreset] = {p.id: p for p in FONT_PRESETS}


@lru_cache(maxsize=64)
def _font_cmap(path: str) -> frozenset[int] | None:
    if not Path(path).is_file():
        return None
    try:
        with TTFont(path, fontNumber=0) as font:
            cmap = font.getBestCmap() or {}
            return frozenset(cmap.keys())
    except (OSError, ValueError, TTLibError, AssertionError):
        return None


# ---------------------------------------------------------------------------
# User-uploaded custom font storage (.ttf / .otf / .ttc)
# ---------------------------------------------------------------------------

def _custom_index_path() -> Path:
    return CUSTOM_FONTS_DIR / "index.json"


def _load_custom_index() -> list[dict[str, Any]]:
    idx_path = _custom_index_path()
    if not idx_path.is_file():
        return []
    try:
        raw = json.loads(idx_path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
    except (OSError, ValueError):
        return []
    valid: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        fid = item.get("id")
        rel = item.get("file")
        if not isinstance(fid, str) or not isinstance(rel, str):
            continue
        font_path = CUSTOM_FONTS_DIR / rel
        if font_path.is_file():
            valid.append(item)
    return valid


def _save_custom_index(items: list[dict[str, Any]]) -> None:
    CUSTOM_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    _custom_index_path().write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _extract_font_display_name(tt: TTFont, fallback_stem: str) -> str:
    """Extract a readable family/full name (preferring Simplified Chinese) from OpenType name table."""
    name_table = tt.get("name")
    if name_table is not None:
        # Prefer Simplified Chinese (0x0804) Windows Unicode records, then English (0x0409)
        for target_lang in (0x0804, 0x0404, 0x0409):
            for name_id in (4, 1):
                rec = name_table.getName(name_id, 3, 1, target_lang)
                if rec is not None:
                    text = rec.toUnicode().strip()
                    if text:
                        return text[:40]
        for name_id in (4, 1):
            try:
                text = (name_table.getBestFullName() if name_id == 4 else name_table.getBestFamilyName()) or ""
                text = text.strip()
                if text:
                    return text[:40]
            except Exception:
                pass
    clean = re.sub(r"\s+", " ", fallback_stem).strip()
    return (clean or "自定义字体")[:40]


def save_custom_font(filename: str, data_base64: str, label: str | None = None) -> dict[str, Any]:
    """Validate and store a user-uploaded .ttf / .otf / .ttc font file."""
    clean_name = Path(filename or "").name
    suffix = Path(clean_name).suffix.lower()
    if suffix not in ALLOWED_CUSTOM_FONT_SUFFIXES:
        raise ValueError("仅支持上传 .ttf、.otf 或 .ttc 格式字体文件")

    payload = (data_base64 or "").strip()
    if "," in payload and payload.lower().startswith("data:"):
        payload = payload.split(",", 1)[1]
    if not payload:
        raise ValueError("字体文件内容为空")

    # Quick upper-bound check before base64 decoding to prevent excessive memory allocation
    if len(payload) > int(MAX_CUSTOM_FONT_BYTES * 1.4) + 128:
        raise ValueError("字体文件过大，请上传不超过 25 MB 的字体文件")

    try:
        raw_bytes = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("字体文件 Base64 编码无效") from exc

    if len(raw_bytes) < 64:
        raise ValueError("字体文件内容过小，不是有效的字体文件")
    if len(raw_bytes) > MAX_CUSTOM_FONT_BYTES:
        raise ValueError("字体文件过大，请上传不超过 25 MB 的字体文件")

    # Validate font structure and cmap using fontTools
    try:
        with TTFont(io.BytesIO(raw_bytes), fontNumber=0) as tt:
            cmap = tt.getBestCmap() or {}
            if not cmap:
                raise ValueError("字体文件缺少字符映射表（cmap），无法用于汉字渲染")
            cjk_count = sum(1 for cp in cmap if 0x4E00 <= cp <= 0x9FFF)
            glyph_count = len(cmap)
            auto_label = _extract_font_display_name(tt, Path(clean_name).stem)
    except ValueError:
        raise
    except (OSError, TTLibError, AssertionError, KeyError, IndexError) as exc:
        raise ValueError("无法解析字体文件，请确认上传的是有效的 TTF/OTF 字体") from exc

    digest = hashlib.sha256(raw_bytes).hexdigest()[:12]
    font_id = f"custom_{digest}"
    stored_filename = f"{font_id}{suffix}"
    CUSTOM_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    dest = CUSTOM_FONTS_DIR / stored_filename
    dest.write_bytes(raw_bytes)

    # Verify Pillow can load and measure a glyph from the saved font file
    try:
        probe = ImageFont.truetype(str(dest), 64)
        sample_cp = next((cp for cp in (ord("福"), ord("A"), ord("0")) if cp in cmap), next(iter(cmap)))
        probe.getbbox(chr(sample_cp))
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise ValueError("字体文件无法被渲染引擎加载，请尝试其他 TTF/OTF 字体") from exc

    final_label = (label or "").strip()[:40] or auto_label
    hint = f"自定义字体 · 含 {cjk_count} 个常用汉字" if cjk_count > 0 else f"自定义字体 · 共 {glyph_count} 字符"

    items = [item for item in _load_custom_index() if item.get("id") != font_id]
    entry = {
        "id": font_id,
        "label": final_label,
        "hint": hint,
        "file": stored_filename,
        "glyphCount": glyph_count,
        "cjkCount": cjk_count,
    }
    items.append(entry)
    _save_custom_index(items)
    _font_cmap.cache_clear()

    return {
        "id": font_id,
        "label": final_label,
        "hint": hint,
        "bundled": False,
        "custom": True,
    }


def delete_custom_font(font_id: str) -> bool:
    """Remove a user-uploaded custom font by ID."""
    if not font_id.startswith("custom_"):
        return False
    items = _load_custom_index()
    kept: list[dict[str, Any]] = []
    removed = False
    for item in items:
        if item.get("id") == font_id:
            removed = True
            rel = item.get("file")
            if isinstance(rel, str):
                (CUSTOM_FONTS_DIR / rel).unlink(missing_ok=True)
        else:
            kept.append(item)
    if removed:
        _save_custom_index(kept)
        _font_cmap.cache_clear()
    return removed


def get_custom_font(font_id: str) -> dict[str, Any] | None:
    if not font_id.startswith("custom_"):
        return None
    for item in _load_custom_index():
        if item.get("id") == font_id:
            font_path = CUSTOM_FONTS_DIR / str(item["file"])
            if font_path.is_file():
                return {**item, "path": str(font_path)}
    return None


def get_font_label(font_id: str) -> str | None:
    preset = FONT_PRESET_MAP.get(font_id)
    if preset is not None:
        return preset.label
    custom = get_custom_font(font_id)
    if custom is not None:
        return str(custom.get("label") or font_id)
    return None


def list_available_fonts() -> list[dict[str, Any]]:
    """Return available built-in (bundled OFL + local system) and custom uploaded fonts."""
    available: list[dict[str, Any]] = []
    seen_files: set[str] = set()
    env_font = os.environ.get("PAPERCUT_FONT", "").strip()

    for preset in FONT_PRESETS:
        matched_path: Path | None = None
        if preset.id == "default" and env_font and Path(env_font).is_file():
            matched_path = Path(env_font).resolve()
        else:
            for cand in preset.candidates:
                p = Path(cand)
                if p.is_file():
                    matched_path = p.resolve()
                    break
        if matched_path is None:
            continue
        key = str(matched_path).lower()
        if key in seen_files:
            continue
        seen_files.add(key)
        available.append(
            {
                "id": preset.id,
                "label": preset.label,
                "hint": preset.hint,
                "bundled": preset.bundled,
                "custom": False,
            }
        )

    for item in _load_custom_index():
        available.append(
            {
                "id": str(item["id"]),
                "label": str(item["label"]),
                "hint": str(item.get("hint") or "自定义字体"),
                "bundled": False,
                "custom": True,
            }
        )
    return available


def resolve_font_path(text: str, font_id: str) -> tuple[str | None, bool]:
    """Find the best font file covering every character in ``text``.

    Returns ``(path, used_fallback)``.
    """
    env_font = os.environ.get("PAPERCUT_FONT", "").strip()
    primary_candidates: list[str] = []
    primary_direct_count = 1

    preset = FONT_PRESET_MAP.get(font_id)
    if preset is not None:
        primary_candidates = list(preset.candidates)
        if env_font and font_id == "default":
            primary_candidates.insert(0, env_font)
        # All candidates inside the same style preset count as in-style if default,
        # while for bundled calligraphy styles falling off candidate[0] signals a fallback.
        primary_direct_count = len(primary_candidates) if font_id == "default" else 1
    else:
        custom = get_custom_font(font_id)
        if custom is None:
            return None, False
        primary_candidates = [str(custom["path"])]
        primary_direct_count = 1

    fallback_candidates: list[str] = []
    if env_font:
        fallback_candidates.append(env_font)
    for fallback_id in ("kaiti", "songti", "default"):
        fallback_candidates.extend(FONT_PRESET_MAP[fallback_id].candidates)

    need = [ord(c) for c in text]
    seen: set[str] = set()
    for idx, path in enumerate(primary_candidates + fallback_candidates):
        if not path or path in seen:
            continue
        seen.add(path)
        cmap = _font_cmap(path)
        if cmap is None:
            continue
        if all(code in cmap for code in need):
            is_fallback = idx >= primary_direct_count
            return path, is_fallback
    return None, False


def render_glyph_mask(
    text: str,
    font_path: str,
    size: int,
    line_width: float,
    box_padding: int,
) -> np.ndarray:
    """Render centered, smoothly thickened boolean glyph mask."""
    probe = ImageFont.truetype(font_path, 256)
    box = probe.getbbox(text)
    target = max(64, size - box_padding * 2)
    ratio = min(target / max(1, box[2] - box[0]), target / max(1, box[3] - box[1]))
    font = ImageFont.truetype(font_path, max(12, int(256 * ratio)))
    box = font.getbbox(text)

    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    x = (size - (box[2] - box[0])) / 2 - box[0]
    y = (size - (box[3] - box[1])) / 2 - box[1]
    draw.text((x, y), text, fill=255, font=font)

    mask = (np.asarray(img) > 127).astype(np.uint8)
    k = max(1, round(line_width * 3))
    if k > 1:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        mask = cv2.dilate(mask, kernel)
    # Mild blur + re-threshold softens pixelated stair-steps after heavy dilation.
    if k >= 5:
        smooth = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigmaX=1.2)
        mask = (smooth >= 0.45).astype(np.uint8)
    return mask.astype(bool)


# ---------------------------------------------------------------------------
# Decorative frames & interior regions
# ---------------------------------------------------------------------------

def _polar_polygon(size: int, radius_fn, samples: int = 360) -> np.ndarray:
    c = (size - 1) / 2.0
    angles = np.linspace(0.0, 2.0 * np.pi, samples, endpoint=False)
    radii = radius_fn(angles)
    xs = c + radii * np.cos(angles)
    ys = c + radii * np.sin(angles)
    return np.round(np.column_stack((xs, ys))).astype(np.int32)


def build_frame(size: int, frame: str) -> tuple[np.ndarray, np.ndarray, int]:
    """Return ``(frame_border, interior_mask, recommended_glyph_padding)``."""
    c = size // 2
    border = np.zeros((size, size), np.uint8)
    interior = np.zeros((size, size), np.uint8)

    if frame == "square":
        # Preserve pixel (32, 32) on the outer frame for API compatibility.
        cv2.rectangle(interior, (32, 32), (size - 33, size - 33), 1, -1)
        cv2.rectangle(border, (32, 32), (size - 33, size - 33), 1, 14)
        cv2.rectangle(border, (58, 58), (size - 59, size - 59), 1, 6)
        # Subtle corner fretwork squares
        corner = 44
        for cx0, cy0 in (
            (58, 58),
            (size - 59 - corner, 58),
            (58, size - 59 - corner),
            (size - 59 - corner, size - 59 - corner),
        ):
            cv2.rectangle(border, (cx0, cy0), (cx0 + corner, cy0 + corner), 1, 6)
        return border.astype(bool), interior.astype(bool), 138

    if frame == "circle":
        r_out = size // 2 - 24
        cv2.circle(interior, (c, c), r_out, 1, -1)
        cv2.circle(border, (c, c), r_out, 1, 14)
        cv2.circle(border, (c, c), r_out - 26, 1, 6)
        # Decorative bead notches around the outer ring gap
        bead_r = r_out - 13
        for k in range(36):
            a = (2.0 * np.pi * k) / 36.0
            bx = int(round(c + np.cos(a) * bead_r))
            by = int(round(c + np.sin(a) * bead_r))
            cv2.circle(border, (bx, by), 5, 1, -1)
        return border.astype(bool), interior.astype(bool), 165

    if frame == "diamond":
        half = size // 2 - 26
        outer = np.array([[c, c - half], [c + half, c], [c, c + half], [c - half, c]], np.int32)
        inner_h = half - 30
        inner = np.array([[c, c - inner_h], [c + inner_h, c], [c, c + inner_h], [c - inner_h, c]], np.int32)
        cv2.fillPoly(interior, [outer], 1)
        cv2.polylines(border, [outer], True, 1, 16, cv2.LINE_AA)
        cv2.polylines(border, [inner], True, 1, 6, cv2.LINE_AA)
        # Corner cloud diamond accents on the four tips
        for tip in outer:
            cv2.circle(border, (int(tip[0]), int(tip[1])), 16, 1, -1)
            cv2.circle(border, (int(tip[0]), int(tip[1])), 7, 0, -1)
        return border.astype(bool), interior.astype(bool), 225

    if frame == "petal":
        # 12-petal lotus / plum blossom medallion
        outer_poly = _polar_polygon(
            size,
            lambda a: size * 0.445 + size * 0.032 * np.cos(12.0 * a),
            samples=720,
        )
        inner_poly = _polar_polygon(
            size,
            lambda a: size * 0.415 + size * 0.025 * np.cos(12.0 * a),
            samples=720,
        )
        cv2.fillPoly(interior, [outer_poly], 1)
        cv2.polylines(border, [outer_poly], True, 1, 14, cv2.LINE_AA)
        cv2.polylines(border, [inner_poly], True, 1, 6, cv2.LINE_AA)
        # Subtle petal tip pearls
        for k in range(12):
            a = (2.0 * np.pi * k) / 12.0
            px = int(round(c + np.cos(a) * size * 0.445))
            py = int(round(c + np.sin(a) * size * 0.445))
            cv2.circle(border, (px, py), 6, 1, -1)
        return border.astype(bool), interior.astype(bool), 185

    if frame == "scallop":
        # 36-tooth sawtooth folk window-flower border
        outer_poly = _polar_polygon(
            size,
            lambda a: size * 0.435 + size * 0.038 * np.abs(np.sin(18.0 * a)),
            samples=720,
        )
        cv2.fillPoly(interior, [outer_poly], 1)
        cv2.polylines(border, [outer_poly], True, 1, 12, cv2.LINE_AA)
        cv2.circle(border, (c, c), int(round(size * 0.415)), 1, 8)
        cv2.circle(border, (c, c), int(round(size * 0.392)), 1, 4)
        return border.astype(bool), interior.astype(bool), 185

    # frame == 'none': interior defaults to an invisible rounded plaque if needed
    cv2.circle(interior, (c, c), size // 2 - 28, 1, -1)
    return border.astype(bool), interior.astype(bool), 96


# ---------------------------------------------------------------------------
# Background lattice patterns (with breathing halo around the glyph)
# ---------------------------------------------------------------------------

def build_background_pattern(size: int, pattern: str) -> np.ndarray:
    """Return boolean rib mask for traditional paper-cut background lattices."""
    if pattern == "none":
        return np.zeros((size, size), bool)

    ribs = np.zeros((size, size), np.uint8)
    c = (size - 1) / 2.0

    if pattern == "ice":
        # Deterministic Voronoi ice-crack ribs computed via distanceTransformWithLabels.
        rng = np.random.default_rng(2026)
        grid_n = 7
        cell = size / grid_n
        seeds = np.zeros((size, size), np.uint8)
        for gy in range(grid_n):
            for gx in range(grid_n):
                sx = int(np.clip((gx + 0.18 + rng.random() * 0.64) * cell, 4, size - 5))
                sy = int(np.clip((gy + 0.18 + rng.random() * 0.64) * cell, 4, size - 5))
                seeds[sy, sx] = 1
        # Invert so seeds are 0 (foreground) for distance transform labels.
        _, vor = cv2.distanceTransformWithLabels((1 - seeds).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP)
        edge = np.zeros((size, size), np.uint8)
        edge[:, 1:] |= (vor[:, 1:] != vor[:, :-1]).astype(np.uint8)
        edge[1:, :] |= (vor[1:, :] != vor[:-1, :]).astype(np.uint8)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        ribs = cv2.dilate(edge, kernel)
        return ribs.astype(bool)

    if pattern == "lattice":
        step = 68
        for offset in range(-size, size * 2, step):
            cv2.line(ribs, (offset, 0), (offset + size, size), 1, 7, cv2.LINE_8)
            cv2.line(ribs, (offset, size), (offset + size, 0), 1, 7, cv2.LINE_8)
        # Small diamond knots at every intersection
        for y in range(0, size, step):
            for x in range(0, size, step):
                pts = np.array([[x, y - 10], [x + 10, y], [x, y + 10], [x - 10, y]], np.int32)
                cv2.fillPoly(ribs, [pts], 1)
        return ribs.astype(bool)

    if pattern == "rays":
        rays = 24
        reach = int(np.hypot(size, size))
        for k in range(rays):
            a = (2.0 * np.pi * k) / rays
            x2 = int(round(c + np.cos(a) * reach))
            y2 = int(round(c + np.sin(a) * reach))
            cv2.line(ribs, (int(round(c)), int(round(c))), (x2, y2), 1, 7, cv2.LINE_8)
        for rr in (int(size * 0.22), int(size * 0.34)):
            cv2.circle(ribs, (int(round(c)), int(round(c))), rr, 1, 6)
        return ribs.astype(bool)

    return np.zeros((size, size), bool)


# ---------------------------------------------------------------------------
# Distance-transform + local ridge / structure-tensor inner stroke carving
# ---------------------------------------------------------------------------

def _stroke_tangents(dist: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Estimate unit stroke-axis tangent field from smoothed distance gradient."""
    smooth = cv2.GaussianBlur(dist, (0, 0), sigmaX=2.2)
    gx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1, ksize=3)
    # Structure tensor J = G * [gx^2, gx*gy; gx*gy, gy^2]
    jxx = cv2.GaussianBlur(gx * gx, (0, 0), sigmaX=4.0)
    jxy = cv2.GaussianBlur(gx * gy, (0, 0), sigmaX=4.0)
    jyy = cv2.GaussianBlur(gy * gy, (0, 0), sigmaX=4.0)
    # Dominant gradient angle = 0.5 * atan2(2*jxy, jxx - jyy); tangent is +90 deg
    grad_angle = 0.5 * np.arctan2(2.0 * jxy, jxx - jyy)
    tan_angle = grad_angle + (np.pi / 2.0)
    return np.cos(tan_angle), np.sin(tan_angle)


def _ridge_points(dist: np.ndarray, min_dist: float, step: int = 3) -> list[tuple[float, int, int]]:
    """Fast sub-sampled local ridge detector on the distance transform field."""
    h, w = dist.shape
    smooth = cv2.GaussianBlur(dist, (0, 0), sigmaX=1.2)
    candidates: list[tuple[float, int, int]] = []
    # Check 3x3 cross-neighborhood maxima above min_dist
    ys, xs = np.nonzero(smooth >= min_dist)
    for y, x in zip(ys[::step], xs[::step]):
        if y < 2 or y >= h - 2 or x < 2 or x >= w - 2:
            continue
        v = float(smooth[y, x])
        # A ridge point is a local peak in at least one axial pair (H, V, or diagonal).
        is_peak = (
            (v >= smooth[y, x - 2] and v >= smooth[y, x + 2])
            or (v >= smooth[y - 2, x] and v >= smooth[y + 2, x])
            or (v >= smooth[y - 2, x - 2] and v >= smooth[y + 2, x + 2])
            or (v >= smooth[y - 2, x + 2] and v >= smooth[y + 2, x - 2])
        )
        if is_peak:
            candidates.append((float(dist[y, x]), int(x), int(y)))
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates


def carve_glyph_interior(glyph: np.ndarray, carving: str) -> np.ndarray:
    """Carve decorative motifs strictly inside thick strokes without breaking edges."""
    if carving == "none" or not glyph.any():
        return glyph

    h, w = glyph.shape
    dist = cv2.distanceTransform(glyph.astype(np.uint8), cv2.DIST_L2, 5)
    vals = dist[glyph]
    max_d = float(vals.max())
    if max_d < 8.0:
        return glyph

    if carving == "hollow":
        # Double-hook (双钩空心): carve continuous core leaving safe wall on both sides.
        wall = max(5.5, min(14.0, float(np.percentile(vals, 85)) * 0.56))
        carve = dist > wall
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        carve = cv2.morphologyEx(carve.astype(np.uint8), cv2.MORPH_OPEN, kernel).astype(bool)
        # Ensure we never delete the glyph completely on ultra-thin characters.
        out = glyph & ~carve
        return out if out.any() else glyph

    carve = np.zeros((h, w), np.uint8)
    safe_margin = max(4.2, min(6.8, max_d * 0.22))
    safe_zone = dist >= safe_margin

    if carving == "dot":
        min_d = max(9.0, safe_margin + 3.5)
        candidates = _ridge_points(dist, min_d, step=3)
        placed: list[tuple[int, int, float]] = []
        for d, x, y in candidates:
            r = max(3.2, min(11.0, (d - safe_margin) * 0.72))
            if r < 3.0:
                continue
            min_gap = max(24.0, r * 3.4)
            if any((x - px) ** 2 + (y - py) ** 2 < max(min_gap, pr * 3.2) ** 2 for px, py, pr in placed):
                continue
            cv2.circle(carve, (x, y), int(round(r)), 1, -1)
            placed.append((x, y, r))
        return glyph & ~(carve.astype(bool) & safe_zone)

    if carving == "crescent":
        tx_map, ty_map = _stroke_tangents(dist)
        safe_margin = max(4.8, min(7.5, max_d * 0.25))
        safe_zone = dist >= safe_margin
        min_d = max(10.5, safe_margin + 4.5)
        candidates = _ridge_points(dist, min_d, step=3)
        placed_pts: list[tuple[int, int, float]] = []
        for d, x, y in candidates:
            half_w = max(2.8, min(8.5, (d - safe_margin) * 0.58))
            half_l = max(9.0, min(28.0, half_w * 2.8))
            spacing = max(36.0, half_l * 2.25)
            if any((x - px) ** 2 + (y - py) ** 2 < max(spacing, ps) ** 2 for px, py, ps in placed_pts):
                continue
            tx = float(tx_map[y, x])
            ty = float(ty_map[y, x])
            nx, ny = -ty, tx
            # Sleek crescent / willow-leaf polygon bent slightly along the normal
            t_vals = np.linspace(-1.0, 1.0, 15)
            bend = half_w * 0.35
            upper = []
            lower = []
            for t in t_vals:
                envelope = (1.0 - t * t) ** 0.85
                cx_t = x + tx * (t * half_l)
                cy_t = y + ty * (t * half_l)
                camber = bend * (1.0 - t * t)
                upper.append((cx_t + nx * (camber + half_w * 0.82 * envelope), cy_t + ny * (camber + half_w * 0.82 * envelope)))
                lower.append((cx_t + nx * (camber - half_w * 0.48 * envelope), cy_t + ny * (camber - half_w * 0.48 * envelope)))
            poly = np.round(np.array(upper + lower[::-1], np.float32)).astype(np.int32)
            cv2.fillPoly(carve, [poly], 1)
            placed_pts.append((x, y, spacing))
        return glyph & ~(carve.astype(bool) & safe_zone)

    return glyph


def _carve_intaglio_plaque_motifs(
    plaque: np.ndarray,
    glyph_halo: np.ndarray,
    carving: str,
) -> np.ndarray:
    """In intaglio mode, carve subtle matching motifs into the surrounding red plaque."""
    if carving == "none":
        return plaque
    free = plaque & ~glyph_halo
    if not free.any():
        return plaque

    dist = cv2.distanceTransform(free.astype(np.uint8), cv2.DIST_L2, 5)
    h, w = plaque.shape
    carve = np.zeros((h, w), np.uint8)
    safe = dist >= 8.0

    if carving == "hollow":
        # Thin double-outline ring around the glyph cutout for crisp layered elegance
        ring = cv2.dilate(glyph_halo.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))).astype(bool)
        ring &= ~cv2.dilate(glyph_halo.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(bool)
        return plaque & ~(ring & safe)

    # For 'dot' and 'crescent', scatter restrained pearls / willow slits on open plaque areas
    spacing = 54.0 if carving == "dot" else 68.0
    for y in range(48, h - 48, 22):
        for x in range(48, w - 48, 22):
            if dist[y, x] < 16.0:
                continue
            if (x // 22 + y // 22) % 2 != 0:
                continue
            if carve[max(0, y - int(spacing * 0.6)) : y + int(spacing * 0.6), max(0, x - int(spacing * 0.6)) : x + int(spacing * 0.6)].any():
                continue
            if carving == "dot":
                cv2.circle(carve, (x, y), 6, 1, -1)
            else:
                angle = np.arctan2(y - h / 2.0, x - w / 2.0) + np.pi / 2.0
                dx = np.cos(angle) * 14.0
                dy = np.sin(angle) * 14.0
                cv2.line(carve, (int(round(x - dx)), int(round(y - dy))), (int(round(x + dx)), int(round(y + dy))), 1, 5, cv2.LINE_AA)
    return plaque & ~(carve.astype(bool) & safe)


# ---------------------------------------------------------------------------
# Prim's MST shortest-bridge connectivity repair
# ---------------------------------------------------------------------------

def connect_components_mst(mask: np.ndarray, bridge_width: int = 8) -> tuple[np.ndarray, int]:
    """Connect disconnected paper islands using Prim's MST shortest bridges.

    Runs distance transforms at half resolution for speed while drawing crisp
    rounded full-resolution bridges (guaranteed 4-connected).
    """
    labels, regions = components(mask)
    if len(regions) <= 1 or len(regions) > 128:
        return mask, 0

    h, w = mask.shape
    scale = 2 if max(h, w) >= 768 else 1
    sh, sw = h // scale, w // scale
    small_labels = (
        cv2.resize(labels.astype(np.int32), (sw, sh), interpolation=cv2.INTER_NEAREST)
        if scale > 1
        else labels
    )

    # Identify largest component as root anchor.
    anchor = 1 + max(range(len(regions)), key=lambda i: regions[i].area)
    merged: set[int] = {anchor}
    remaining: set[int] = set(range(1, len(regions) + 1)) - merged
    # Map each component to a representative list of small pixels (or fallback full-res).
    comp_small_pts: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    for cid in remaining:
        yy, xx = np.nonzero(small_labels == cid)
        if len(yy) > 0:
            comp_small_pts[cid] = (yy, xx)
        else:
            # Tiny island vanished under downsampling — keep full-res center.
            r = regions[cid - 1]
            comp_small_pts[cid] = (
                np.array([min(sh - 1, (r.y + r.h // 2) // scale)]),
                np.array([min(sw - 1, (r.x + r.w // 2) // scale)]),
            )

    connected_small = np.isin(small_labels, list(merged))
    out = mask.astype(np.uint8)
    thickness = max(4, int(bridge_width))
    bridges_added = 0

    while remaining:
        dist, nearest = cv2.distanceTransformWithLabels(
            (~connected_small).astype(np.uint8),
            cv2.DIST_L2,
            5,
            labelType=cv2.DIST_LABEL_PIXEL,
        )
        ys_root, xs_root = np.nonzero(connected_small)
        if len(ys_root) == 0:
            break
        lookup = np.zeros((int(nearest.max()) + 1, 2), np.int32)
        lookup[nearest[ys_root, xs_root]] = np.column_stack((xs_root, ys_root))

        best_cid = -1
        best_dist = float("inf")
        best_p = (0, 0)
        best_q = (0, 0)
        for cid in remaining:
            yy, xx = comp_small_pts[cid]
            idx = int(np.argmin(dist[yy, xx]))
            d = float(dist[yy[idx], xx[idx]])
            if d < best_dist:
                best_dist = d
                best_cid = cid
                sx, sy = int(xx[idx]), int(yy[idx])
                ax, ay = map(int, lookup[nearest[sy, sx]])
                best_p = (sx * scale + scale // 2, sy * scale + scale // 2)
                best_q = (ax * scale + scale // 2, ay * scale + scale // 2)

        if best_cid < 0:
            break
        cv2.line(out, best_p, best_q, 1, thickness, cv2.LINE_8)
        # Round bridge endpoints subtly so seams blend smoothly.
        cv2.circle(out, best_p, max(2, thickness // 2), 1, -1)
        cv2.circle(out, best_q, max(2, thickness // 2), 1, -1)
        merged.add(best_cid)
        remaining.remove(best_cid)
        connected_small |= small_labels == best_cid
        bridges_added += 1

    # Final exact full-res check for any residual 1px diagonal-only detachment
    final_labels, final_regions = components(out.astype(bool))
    if len(final_regions) > 1 and len(final_regions) <= 32:
        anchor = 1 + max(range(len(final_regions)), key=lambda i: final_regions[i].area)
        root = final_labels == anchor
        dist, nearest = cv2.distanceTransformWithLabels((~root).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys_r, xs_r = np.nonzero(root)
        lookup = np.zeros((int(nearest.max()) + 1, 2), np.int32)
        lookup[nearest[ys_r, xs_r]] = np.column_stack((xs_r, ys_r))
        for cid in range(1, len(final_regions) + 1):
            if cid == anchor:
                continue
            yy, xx = np.nonzero(final_labels == cid)
            idx = int(np.argmin(dist[yy, xx]))
            px, py = int(xx[idx]), int(yy[idx])
            ax, ay = map(int, lookup[nearest[py, px]])
            cv2.line(out, (px, py), (ax, ay), 1, max(4, thickness), cv2.LINE_8)
            bridges_added += 1

    return out.astype(bool), bridges_added


# ---------------------------------------------------------------------------
# Main composition pipeline
# ---------------------------------------------------------------------------

def compose_artistic_glyph(
    text: str,
    font_path: str,
    size: int,
    *,
    line_width: float = 1.0,
    frame: str = "none",
    polarity: str = "relief",
    carving: str = "none",
    pattern: str = "none",
    connect: bool = True,
) -> tuple[np.ndarray, int, int]:
    """Compose the final binary glyph paper-cut mask.

    Returns ``(mask, n_components, bridges_added)``.
    """
    border, interior, pad = build_frame(size, frame)
    if frame == "none" and polarity == "intaglio":
        # Intaglio needs a solid background plaque to cut the glyph out of.
        pad = 152

    raw_glyph = render_glyph_mask(text, font_path, size, line_width, pad)
    halo_k = max(21, int(round(size * 0.032)))
    if halo_k % 2 == 0:
        halo_k += 1
    glyph_halo = cv2.dilate(
        raw_glyph.astype(np.uint8),
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (halo_k, halo_k)),
    ).astype(bool)

    pattern_ribs = build_background_pattern(size, pattern)

    if polarity == "intaglio":
        # Solid plaque minus carved glyph, plus optional halo motifs and background lattice.
        plaque = interior.copy()
        if frame != "none":
            plaque |= border
        if pattern != "none":
            # In intaglio mode, keep a solid frame rim and solid text halo;
            # apply the lattice only outside the glyph breathing halo.
            inner_plaque = interior & ~border
            halo_band = cv2.dilate(
                raw_glyph.astype(np.uint8),
                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (halo_k + 16, halo_k + 16)),
            ).astype(bool)
            out = border | (inner_plaque & (halo_band | pattern_ribs))
            out &= ~raw_glyph
        else:
            out = plaque & ~raw_glyph
            # Carve a crisp traditional inset white groove inside solid intaglio frames
            if frame != "none":
                inset_k = 35
                inset_fill = cv2.erode(
                    interior.astype(np.uint8),
                    cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (inset_k, inset_k)),
                ).astype(bool)
                groove = inset_fill & ~cv2.erode(
                    inset_fill.astype(np.uint8),
                    cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)),
                ).astype(bool)
                out &= ~(groove & ~glyph_halo)
            out = _carve_intaglio_plaque_motifs(out, glyph_halo, carving)
        # Double-hook carving inside intaglio letters preserves an ultra-fine inner core
        if carving == "hollow" and pattern != "none":
            core = cv2.erode(raw_glyph.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(bool)
            out |= core
    else:
        # Relief (阳刻): carved glyph + decorative frame + lattice outside breathing halo.
        carved_glyph = carve_glyph_interior(raw_glyph, carving)
        out = carved_glyph | border
        if pattern != "none":
            bg = pattern_ribs & interior & ~glyph_halo
            if frame == "none":
                # Keep unframed lattice backgrounds neatly contained by a fine circular rim.
                c = size // 2
                rim = np.zeros((size, size), np.uint8)
                cv2.circle(rim, (c, c), size // 2 - 28, 1, 8)
                bg |= rim.astype(bool)
            out |= bg

    bridges_added = 0
    if connect:
        bridge_w = max(6, round(size * 0.008))
        out, bridges_added = connect_components_mst(out, bridge_width=bridge_w)

    _, final_regions = components(out)
    return out, len(final_regions), bridges_added
