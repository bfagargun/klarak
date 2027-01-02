#!/usr/bin/env python3
"""Logo, site simgeleri ve paylaşım görsellerini üretir.

    pip install pillow
    python3 tools/make_images.py

Ne zaman çalıştırılır: sitenin adı, açılımı, adresi, ana sayfa başlığı ya da menüdeki bölüm adları değiştiğinde
(build.py bunu kendisi fark eder ve görseller eskiyse durur).
Çıktılar src/assets/img/ klasörüne yazılır ve depoya eklenir:

    favicon.svg, icon-32.png, icon-192.png, icon-512.png, apple-touch-icon.png
    og-tr.png, og-en.png   (bağlantı paylaşıldığında görünen 1200x630 görseller)

Logo işareti sitenin adından bağımsızdır (src/templates.py içindeki LOGO_* yolları). Paylaşım
görsellerindeki yazılar site.toml, content/home.toml ve content/ui.toml dosyalarından okunur
(templates.og_text): ad, açılım, ana sayfa başlığı, dört bölüm adı ve, site kendi alan adındaysa, adres.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
import build as B  # noqa: E402
import templates as T  # noqa: E402

IMG = ROOT / "src" / "assets" / "img"
FONTS = ROOT / "src" / "assets" / "fonts"

INK, PAPER, SURFACE = "#0B1A26", "#F3F6F7", "#FFFFFF"
INK_2, MUTED, LINE, LINE_STRONG = "#33475A", "#566878", "#D5DDE3", "#A9B8C3"
TEAL, TEAL_STRONG, VERMILION, SAFFRON = "#087882", "#06626B", "#E0522A", "#EFAE22"
LOGO_STEM, LOGO_A, LOGO_B = "#F3F6F7", "#3CC0C9", "#FF7F57"
TR_ONLY = set("ĞğİŞş")  # bu harfler ayrı (küçük) font dosyasındadır


# ---------------------------------------------------------------- logo

def path_points(d: str, step: float = 0.05) -> list[tuple[float, float]]:
    """Logodaki SVG yolunu (yalnızca M, h ve c komutları) nokta dizisine çevirir."""
    tokens = re.findall(r"[Mhc]|-?\d*\.?\d+", d)
    pts: list[tuple[float, float]] = []
    x = y = 0.0
    i = 0
    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd == "M":
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            pts.append((x, y))
        elif cmd == "h":
            x2 = x + float(tokens[i])
            i += 1
            n = max(2, int(abs(x2 - x) / step))
            pts += [(x + (x2 - x) * k / n, y) for k in range(1, n + 1)]
            x = x2
        elif cmd == "c":
            c = [float(v) for v in tokens[i:i + 6]]
            i += 6
            p0, p1, p2, p3 = (x, y), (x + c[0], y + c[1]), (x + c[2], y + c[3]), (x + c[4], y + c[5])
            n = 160
            for k in range(1, n + 1):
                t = k / n
                a, b, cc, dd = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
                pts.append((a * p0[0] + b * p1[0] + cc * p2[0] + dd * p3[0], a * p0[1] + b * p1[1] + cc * p2[1] + dd * p3[1]))
            x, y = p3
        else:
            raise ValueError(f"beklenmeyen yol komutu: {cmd}")
    return pts


def draw_mark(draw: ImageDraw.ImageDraw, ox: float, oy: float, size: float, bg: str | None = INK, radius: float = 8) -> None:
    """Logoyu (32 birimlik kare) verilen konuma ve boyuta çizer."""
    s = size / 32
    if bg:
        draw.rounded_rectangle([ox, oy, ox + size, oy + size], radius=radius * s, fill=bg)
    r = 1.3 * s  # çizgi kalınlığı 2.6 birim
    for d, color in ((T.LOGO_ARM_A, LOGO_A), (T.LOGO_ARM_B, LOGO_B), (T.LOGO_STEM, LOGO_STEM)):
        for px, py in path_points(d):
            cx, cy = ox + px * s, oy + py * s
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def icon(size: int, rounded: bool = True) -> Image.Image:
    scale = 4
    big = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    draw_mark(ImageDraw.Draw(big), 0, 0, size * scale, radius=8 if rounded else 0)
    return big.resize((size, size), Image.LANCZOS)


def favicon_svg() -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
            '<style>@media (prefers-color-scheme: dark){rect{fill:#1C2D3B}}</style>'
            f'<rect width="32" height="32" rx="8" fill="{INK}"/>'
            '<g fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{T.LOGO_ARM_A}" stroke="{LOGO_A}"/><path d="{T.LOGO_ARM_B}" stroke="{LOGO_B}"/>'
            f'<path d="{T.LOGO_STEM}" stroke="{LOGO_STEM}"/></g></svg>\n')


# ---------------------------------------------------------------- yazı

class Face:
    """Bir yazı tipi: Latin dosyası ve Türkçeye özgü harflerin bulunduğu küçük dosya birlikte."""

    def __init__(self, stem: str, size: float, weight: int | None = None):
        self.fonts = []
        for part in ("latin", "tr"):
            font = ImageFont.truetype(str(FONTS / stem.format(part=part)), size)
            if weight:
                font.set_variation_by_axes([weight])
            self.fonts.append(font)

    def runs(self, text: str):
        run, current = "", None
        for ch in text:
            font = self.fonts[1] if ch in TR_ONLY else self.fonts[0]
            if font is not current and run:
                yield current, run
                run = ""
            current = font
            run += ch
        if run:
            yield current, run

    def width(self, text: str) -> float:
        return sum(font.getlength(run) for font, run in self.runs(text))

    def draw(self, draw: ImageDraw.ImageDraw, x: float, y: float, text: str, fill: str, tracking: float = 0) -> float:
        """Metni taban çizgisi y olacak biçimde yazar, bittiği x değerini döndürür."""
        if tracking:
            for ch in text:
                x = self.draw(draw, x, y, ch, fill) + tracking
            return x
        for font, run in self.runs(text):
            draw.text((x, y), run, font=font, fill=fill, anchor="ls")
            x += font.getlength(run)
        return x


def wrap(face: Face, text: str, max_width: float) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and face.width(trial) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    lines = lines + [line] if line else lines
    if len(lines) != 2:
        return lines
    # İki satırda en dengeli bölünme seçilir; virgülden sonraki bölünme öne alınır.
    words, best = text.split(), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        wa, wb = face.width(a), face.width(b)
        if max(wa, wb) > max_width:
            continue
        score = max(wa, wb) - (max_width * 0.25 if a[-1] in ",;:" else 0)
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1] if best else lines


# ---------------------------------------------------------------- paylaşım görseli

FOREST = [(0.30, 0.48, 0.70, 22), (0.38, 0.56, 0.76, 30), (0.26, 0.44, 0.66, 18),
          (0.42, 0.61, 0.80, 26), (0.32, 0.50, 0.70, 24), (0.36, 0.58, 0.86, 18)]


def og_image(text: dict) -> Image.Image:
    s = 2  # iki kat büyük çizilir, sonra küçültülür (kenar yumuşatma)
    w, h = 1200 * s, 630 * s
    img = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(img)

    # sağ yarıda nokta ızgarası
    for gx in range(620 * s, w, 22 * s):
        for gy in range(0, h, 22 * s):
            fade = (gx - 620 * s) / (w - 620 * s)
            if fade > 0.08:
                r = 1.3 * s * min(1.0, fade * 1.6)
                d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=LINE_STRONG)

    left = 72 * s
    # logo: işaret, tek parça yazılan ad ve altında açılımı (sitedeki üst bilgiyle aynı kalıp)
    draw_mark(d, left, 56 * s, 72 * s)
    brand = Face("newsreader-display-{part}-normal.woff2", 50 * s, 600)
    sub = Face("ibm-plex-sans-{part}-normal.woff2", 23 * s, 500)
    brand.draw(d, left + 92 * s, 97 * s, text["name"], INK)
    sub.draw(d, left + 93 * s, 127 * s, text["expansion"], INK_2, tracking=0.25 * s)

    # başlık
    col = 640 * s
    size = 70
    while size > 50:   # başlık en çok iki satır, vurgulu bölüm tek satır olana kadar küçülür
        head = Face("newsreader-display-{part}-normal.woff2", size * s, 500)
        em = Face("newsreader-display-{part}-italic.woff2", size * s, 500)
        if len(wrap(head, text["title"], col)) <= 2 and len(wrap(em, text["em"], col)) <= 1:
            break
        size -= 2
    head = Face("newsreader-display-{part}-normal.woff2", size * s, 500)
    em = Face("newsreader-display-{part}-italic.woff2", size * s, 500)
    lines = [(head, line, INK) for line in wrap(head, text["title"], col)]
    lines += [(em, line, TEAL_STRONG) for line in wrap(em, text["em"], col)]
    lead = size * 1.08 * s
    y = 340 * s - (len(lines) - 1) * lead / 2   # logo ile alt yazı arasında ortalanır
    for face, line, fill in lines:
        face.draw(d, left, y, line, fill)
        y += lead

    # sitenin bölümleri; site kendi alan adındaysa altında adresi
    mono = Face("ibm-plex-mono-{part}-500.woff2", 19 * s)
    base = (548 if text["host"] else 566) * s
    d.rounded_rectangle([left, base - 13 * s, left + 22 * s, base - 4 * s], radius=2 * s, fill=TEAL)
    d.rectangle([left + 22 * s, base - 13 * s, left + 33 * s, base - 4 * s], fill=VERMILION)
    d.rounded_rectangle([left + 22 * s, base - 13 * s, left + 44 * s, base - 4 * s], radius=2 * s, fill=VERMILION)
    upper = T.tr_upper if text["lang"] == "tr" else str.upper
    mono.draw(d, left + 60 * s, base, " \u00b7 ".join(upper(label) for label in text["sections"]), MUTED, tracking=2.2 * s)
    if text["host"]:
        mono.draw(d, left, base + 36 * s, text["host"], INK_2)

    # sağda küçük orman grafiği
    cx0, cy0, cw, ch = 792 * s, 96 * s, 336 * s, 438 * s
    d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=16 * s, fill=SURFACE, outline=LINE, width=2 * s)
    px0, px1 = cx0 + 36 * s, cx0 + cw - 36 * s
    null_x = px0 + (px1 - px0) * 0.22
    top, step = cy0 + 62 * s, 48 * s
    for yy in range(int(cy0 + 34 * s), int(cy0 + ch - 34 * s), 14 * s):
        d.line([null_x, yy, null_x, yy + 7 * s], fill=LINE_STRONG, width=2 * s)
    for i, (lo, est, hi, box) in enumerate(FOREST):
        yy = top + i * step
        x_lo, x_est, x_hi = (px0 + (px1 - px0) * v for v in (lo, est, hi))
        d.line([x_lo, yy, x_hi, yy], fill=INK_2, width=3 * s)
        for xx in (x_lo, x_hi):
            d.line([xx, yy - 7 * s, xx, yy + 7 * s], fill=INK_2, width=3 * s)
        half = box * s / 2
        d.rectangle([x_est - half, yy - half, x_est + half, yy + half], fill=TEAL if i % 2 == 0 else VERMILION)
    yy = top + len(FOREST) * step + 10 * s
    d.line([px0 - 12 * s, yy - 30 * s, px1 + 12 * s, yy - 30 * s], fill=LINE, width=2 * s)
    mid, half = px0 + (px1 - px0) * 0.54, 46 * s
    d.polygon([(mid - half, yy), (mid, yy - 17 * s), (mid + half, yy), (mid, yy + 17 * s)], fill=SAFFRON, outline=INK, width=2 * s)

    return img.resize((1200, 630), Image.LANCZOS)


def main() -> int:
    site, content = B.load_all()
    IMG.mkdir(parents=True, exist_ok=True)
    (IMG / "favicon.svg").write_text(favicon_svg(), encoding="utf-8", newline="\n")
    icon(32).save(IMG / "icon-32.png")
    icon(192).save(IMG / "icon-192.png")
    icon(512).save(IMG / "icon-512.png")
    icon(180, rounded=False).save(IMG / "apple-touch-icon.png")

    for lang, text in T.og_text(site, content).items():
        og_image({**text, "lang": lang}).save(IMG / f"og-{lang}.png")

    (ROOT / "tools" / "images.stamp").write_text(B.image_stamp(site, content) + "\n", encoding="utf-8", newline="\n")
    print(f"Tamam: logo, simgeler ve paylaşım görselleri -> {IMG.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
