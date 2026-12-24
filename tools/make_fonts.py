#!/usr/bin/env python3
"""Yazı tiplerini Fontsource dosyalarından siteye uygun hâle getirir.

Kullanım (yalnızca yazı tipi değişecekse gerekir):
    pip install fonttools brotli
    npm pack @fontsource-variable/newsreader @fontsource-variable/ibm-plex-sans @fontsource/ibm-plex-mono
    (paketleri açın)  python3 tools/make_fonts.py <newsreader/files> <plex-sans/files> <plex-mono/files>

Ne yapar:
  * Newsreader: optik boyut ekseni başlık boyutuna (72) sabitlenir, kalınlık 400-700 arası değişken kalır.
  * IBM Plex Sans: kalınlık 400-700 arası değişken kalır.
  * Her yazı tipi iki dosyadır: "latin" (İngilizce + ç ö ü ı) ve "tr" (yalnızca Ğ ğ İ Ş ş).
    Böylece Türkçe sayfalar koca "latin-ext" dosyasını indirmez.
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "fonts"
TR_ONLY = [0x011E, 0x011F, 0x0130, 0x015E, 0x015F]  # Ğ ğ İ Ş ş  (ı U+0131 "latin" dosyasında)


def save(font, name):
    font.flavor = "woff2"
    path = OUT / name
    font.save(path)
    print(f"{name:44s} {path.stat().st_size/1024:6.1f} KB")


def tr_subset(font):
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.notdef_outline = True
    opts.name_IDs = [1, 2, 3, 4, 6]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=TR_ONLY)
    sub.subset(font)
    return font


def variable(src_dir, stem, out_stem, limits):
    for style in ("normal", "italic"):
        for part in ("latin", "latin-ext"):
            src = Path(src_dir) / f"{stem}-{part}-{'opsz' if 'opsz' in limits else 'wght'}-{style}.woff2"
            font = TTFont(src)
            if part == "latin-ext":
                font = tr_subset(font)  # önce harfleri ayıkla, sonra eksenleri sabitle
            font = instancer.instantiateVariableFont(font, limits)
            save(font, f"{out_stem}-{'tr' if part == 'latin-ext' else 'latin'}-{style}.woff2")


def static(src_dir, stem, out_stem, weights):
    for w in weights:
        for part in ("latin", "latin-ext"):
            font = TTFont(Path(src_dir) / f"{stem}-{part}-{w}-normal.woff2")
            if part == "latin-ext":
                font = tr_subset(font)
            save(font, f"{out_stem}-{'tr' if part == 'latin-ext' else 'latin'}-{w}.woff2")


if __name__ == "__main__":
    newsreader, plex_sans, plex_mono = sys.argv[1:4]
    OUT.mkdir(parents=True, exist_ok=True)
    variable(newsreader, "newsreader", "newsreader-display", {"opsz": 72, "wght": (400, 700)})
    variable(plex_sans, "ibm-plex-sans", "ibm-plex-sans", {"wght": (400, 700)})
    static(plex_mono, "ibm-plex-mono", "ibm-plex-mono", (400, 500))
