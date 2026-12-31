"""Subset open-source (SIL OFL 1.1) calligraphy fonts for offline cross-platform paper-cutting.

Keeps:
- ASCII printable characters (0x20-0x7E)
- Common CJK punctuation
- GB2312 Level-1 (3,755) or Level-1+2 (6,763) Simplified Chinese characters
- Extra traditional/festive paper-cutting & common naming characters (including 囍)

Usage:
    python backend/scripts/subset_fonts.py <src_ttf> <dst_ttf> [--level 1|2]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.subset import Options, Subsetter, load_font, save_font

EXTRA_CHARS = (
    "囍禧祿壽萬龍鳳鶴龜魚蓮蘭梅竹菊歲豐慶賀財寶順發興旺平安吉祥如意春秋冬夏國華愛夢韻雅禪詩書畫"
    "福喜春寿家和睦美满团圆康宁如意鸿运腾飞招财进宝五谷丰登年年有余花开富贵龙凤呈祥百年好合"
    "喆淼垚鑫焱犇骉羴龘朤祎祺琪琦睿宸曦轩萱昊皓宇泽涵熙铭锦钰玥璇璐瑶瑜瑾琳珺霖沐汐澄澈"
    "岚岑翊栩梓桐桉楠楹茗茉芙蓉芷若薇蔚蕴墨砚笙箫弦筝阙鸿鹏鲲骐骥麒麟霄霁霓裳韵韶璟琛珩"
    "琥珀琉璃玮珏琰瑛璨璀曜昱晟晏暄昀昕晔晗晞晖晨烨煜煊熠焕灿灼燃炫烁炯炜"
    "，。！？；：“”‘’（）【】《》—…·、"
)


def collect_gb2312_chars(level: int = 1) -> set[str]:
    """Collect GB2312 Level-1 (rows 0xB0-0xD7, 3755 chars) or Level-1+2 (0xB0-0xF7, 6763 chars)."""
    max_row = 0xD7 if level == 1 else 0xF7
    chars: set[str] = set()
    for lead in range(0xB0, max_row + 1):
        for trail in range(0xA1, 0xFF):
            try:
                ch = bytes([lead, trail]).decode("gb2312")
            except UnicodeDecodeError:
                continue
            chars.add(ch)
    return chars


def build_charset(level: int = 1) -> str:
    chars = {chr(cp) for cp in range(0x20, 0x7F)}
    chars.update(collect_gb2312_chars(level=level))
    chars.update(EXTRA_CHARS)
    return "".join(sorted(chars))


def _rename_font(font, family_name: str) -> None:
    """Update OpenType name table IDs (1, 3, 4, 6) for OFL Reserved Font Name compliance."""
    ps_name = "".join(ch for ch in family_name if ch.isalnum() or ch in ("-", "_")) or "CustomSubset"
    name_table = font["name"]
    for record in list(name_table.names):
        if record.nameID == 1:
            name_table.setName(family_name, 1, record.platformID, record.platEncID, record.langID)
        elif record.nameID == 4:
            name_table.setName(family_name, 4, record.platformID, record.platEncID, record.langID)
        elif record.nameID == 6:
            name_table.setName(ps_name, 6, record.platformID, record.platEncID, record.langID)
        elif record.nameID == 3:
            name_table.setName(f"{ps_name}-subset", 3, record.platformID, record.platEncID, record.langID)


def subset_font(src: Path, dst: Path, level: int = 1, rename: str | None = None) -> dict[str, int]:
    text = build_charset(level=level)
    options = Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.name_legacy = True
    options.name_languages = ["*"]
    options.glyph_names = False
    options.hinting = False
    options.desubroutinize = True

    font = load_font(str(src), options)
    before_glyphs = len(font.getGlyphOrder())
    subsetter = Subsetter(options=options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    if rename:
        _rename_font(font, rename)
    after_glyphs = len(font.getGlyphOrder())
    dst.parent.mkdir(parents=True, exist_ok=True)
    save_font(font, str(dst), options)
    font.close()

    return {
        "before_bytes": src.stat().st_size,
        "after_bytes": dst.stat().st_size,
        "before_glyphs": before_glyphs,
        "after_glyphs": after_glyphs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Subset an OFL TTF/OTF font for paper-cut glyphs.")
    parser.add_argument("src", type=Path)
    parser.add_argument("dst", type=Path)
    parser.add_argument("--level", type=int, choices=(1, 2), default=1, help="GB2312 level (1=3755, 2=6763)")
    parser.add_argument("--rename", type=str, default=None, help="Override font family name (for OFL RFN compliance)")
    args = parser.parse_args()
    stats = subset_font(args.src, args.dst, level=args.level, rename=args.rename)
    print(
        f"{args.src.name} -> {args.dst.name}: "
        f"{stats['before_bytes'] / 1024 / 1024:.2f} MB ({stats['before_glyphs']} glyphs) -> "
        f"{stats['after_bytes'] / 1024 / 1024:.2f} MB ({stats['after_glyphs']} glyphs)"
    )


if __name__ == "__main__":
    main()
