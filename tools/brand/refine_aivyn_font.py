"""Refine the supplied AIVYN font into a deterministic single-layer TTF.

The source font uses COLR/CPAL layers for small decorative marks. Those layers
are rendered inconsistently by some browser/font combinations and make the
terminal leaf look detached. This pass keeps the source glyphs, composes the
letterforms as regular TrueType outlines, removes the decorative layers from
other glyphs, and draws one connected terminal leaf for lowercase ``a``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


DECORATED_BASES = {
    "zero",
    "A",
    "E",
    "Q",
    "Y",
    "i",
    "j",
    "q",
    "y",
    "uni2726",
}


def draw_terminal_leaf(pen: TTGlyphPen) -> None:
    """Draw a small leaf that grows out of the final stroke of lowercase a."""

    # The first contour is the tapered stem. It overlaps the bowl's terminal
    # so the leaf is one continuous gesture rather than a floating ornament.
    pen.moveTo((462, 35))
    pen.qCurveTo((485, 47), (508, 69))
    pen.qCurveTo((486, 55), (467, 44))
    pen.closePath()

    # A soft almond silhouette, intentionally smaller than the bowl and kept
    # inside the original advance width.
    pen.moveTo((505, 68))
    pen.qCurveTo((528, 62), (551, 83))
    pen.qCurveTo((548, 111), (523, 135))
    pen.qCurveTo((505, 113), (501, 88), (505, 68))
    pen.closePath()


def compose_glyph(glyph_set, body_name: str, *, leaf: bool = False):
    pen = TTGlyphPen(glyph_set)
    glyph_set[body_name].draw(pen)
    if leaf:
        draw_terminal_leaf(pen)
    return pen.glyph()


def refine(source: Path, destination: Path) -> None:
    font = TTFont(source)
    glyph_set = font.getGlyphSet()
    color_layers = dict(font["COLR"].ColorLayers) if "COLR" in font else {}

    for base_name, layers in color_layers.items():
        body_name = layers[0].name
        # The a-family receives the connected terminal treatment. Accented
        # variants retain their accent from the primary layer.
        is_a_family = base_name in {
            "a",
            "aacute",
            "acircumflex",
            "adieresis",
            "agrave",
            "aring",
            "atilde",
        }
        if is_a_family:
            font["glyf"][base_name] = compose_glyph(
                glyph_set, body_name, leaf=True
            )
        else:
            # The primary layer is the letterform. This intentionally removes
            # stars/drops from A, i, j, q, y, etc.; they are not part of the
            # brand gesture and were the source of the random-looking marks.
            font["glyf"][base_name] = compose_glyph(
                glyph_set,
                body_name,
                leaf=False,
            )

    if "COLR" in font:
        del font["COLR"]
    if "CPAL" in font:
        del font["CPAL"]

    destination.parent.mkdir(parents=True, exist_ok=True)
    font.save(destination)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    refine(args.source, args.destination)


if __name__ == "__main__":
    main()
