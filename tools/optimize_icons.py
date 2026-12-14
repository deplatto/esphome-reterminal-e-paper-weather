#!/usr/bin/env python3
"""Icon-Pipeline für das reTerminal-E1002-Dashboard.

Erzeugt aus images/*.png (KI-generierte Originale, z.B. 1254x1254 RGBA)
die kleineren Dateien in images_optimized/, die das ESPHome-`image:`-
Platform tatsächlich einbettet (siehe esphome-reterminal-e1002.yaml,
`resize: 150x150`, `transparency: chroma_key`).

ESPHome wandelt den Alphakanal beim Kompilieren selbst in das RGB565-
Chroma-Key-Format um (components/image/__init__.py, ImageRGB565.encode).
Dieses Skript übernimmt daher NUR die Dateigrößen-Optimierung vor dem
Checkout/Build:
  1. Downscale auf die Ziel-Render-Größe (150x150, LANCZOS)
  2. Quantisierung auf eine indizierte Palette inkl. Alphakanal
     (Pillow FASTOCTREE-Quantizer -- erhält Transparenz pro Palette-
     Eintrag, reproduziert damit denselben Dateityp/dieselbe Struktur
     wie die bisherigen images_optimized/*.png)
  3. PNG-Optimierung (optimize=True)

Ergebnis ist nicht byte-identisch mit den bisherigen Dateien (jeder
Quantizer-Lauf kann minimal andere Palette-Zuordnungen treffen), aber
strukturell und visuell gleichwertig (P-Modus mit tRNS-Transparenz,
vergleichbare Dateigröße).

Nutzung:
    pip install Pillow
    python3 tools/optimize_icons.py
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("Pillow fehlt: pip install Pillow", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "images"
DST_DIR = REPO_ROOT / "images_optimized"

# Muss zum `resize:` in esphome-reterminal-e1002.yaml passen.
TARGET_SIZE = (150, 150)


def optimize_one(src_path: Path, dst_path: Path) -> tuple[int, int]:
    im = Image.open(src_path).convert("RGBA")
    im = im.resize(TARGET_SIZE, Image.LANCZOS)
    quantized = im.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    quantized.save(dst_path, optimize=True)
    return src_path.stat().st_size, dst_path.stat().st_size


def main() -> None:
    DST_DIR.mkdir(exist_ok=True)
    pngs = sorted(SRC_DIR.glob("*.png"))
    if not pngs:
        print(f"Keine PNGs in {SRC_DIR} gefunden.", file=sys.stderr)
        sys.exit(1)

    total_src = total_dst = 0
    for src in pngs:
        dst = DST_DIR / src.name
        src_size, dst_size = optimize_one(src, dst)
        total_src += src_size
        total_dst += dst_size
        print(f"{src.name}: {src_size:>8} B -> {dst_size:>7} B")

    print(f"\nGesamt: {total_src} B -> {total_dst} B "
          f"({100 * total_dst / total_src:.1f}% der Originalgröße)")


if __name__ == "__main__":
    main()
