"""YouTube thumbnail: a frame (raw or improved in Gemini) + big outlined headline + smaller line.

usage: python make_thumb.py <image> <out.jpg> "<HEADLINE>" "<second line>" [--plate x0,y0,x1,y1] [--bottom]
Coordinates for --plate are in the source image's pixels. Output is 1280x720 JPEG under 2 MB.
"""
import argparse

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1280, 720
import vfconfig as vf

BLACK_FONT = vf.FONT_BLACK     # headline (Segoe UI Black on Windows)
BOLD_FONT = vf.FONT_BOLD
YELLOW = (255, 214, 0)


def fit_font(draw, text, path, max_w, start):
    size = start
    while size > 20:
        f = ImageFont.truetype(path, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 4
    return ImageFont.truetype(path, size)


def make(src, out, headline, line2, plate=None, bottom=False, shade_k=1.0, left=0.0):
    im = Image.open(src).convert("RGB")
    if plate:
        im.paste(im.crop(plate).filter(ImageFilter.GaussianBlur(14)), plate)
    im = ImageOps.fit(im, (W, H), Image.LANCZOS)
    # darken the top so white and yellow text read on a bright sky
    shade = Image.new("L", (W, H))
    sd = ImageDraw.Draw(shade)
    for y in range(H // 2):
        sd.line([(0, y), (W, y)], fill=int(shade_k * 150 * (1 - y / (H / 2))))
    im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, shade)
    d = ImageDraw.Draw(im)
    # "|" breaks the headline into lines; left (0-1): text block left-aligned in that share of the
    # width, clear of a face on the right (user 20.11.2026: one long line covered the face)
    lines = headline.split("|")
    box = int(left * W) - 40 if left else W - 80
    widest = max(lines, key=lambda s: d.textlength(s, font=ImageFont.truetype(BLACK_FONT, 100)))
    f1 = fit_font(d, widest, BLACK_FONT, box, 130 if len(lines) == 1 else 120)
    y = 22
    for ln in lines:
        tw = d.textlength(ln, font=f1)
        d.text((40 if left else (W - tw) / 2, y), ln, font=f1, fill=YELLOW, stroke_width=8, stroke_fill=(0, 0, 0))
        y += int(f1.size * 1.05)
    if line2:
        f2 = fit_font(d, line2, BOLD_FONT, box if left else W - 120, 64)
        tw = d.textlength(line2, font=f2)
        y2 = y + 18 - int(f1.size * 0.05)
        if bottom:      # under the headline it can cover the forehead (user 14.11.2026): put it at the bottom edge
            shade = Image.new("L", (W, H))
            sd = ImageDraw.Draw(shade)
            for y in range(H - 200, H):
                sd.line([(0, y), (W, y)], fill=int(shade_k * 170 * (y - (H - 200)) / 200))
            im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, shade)
            d = ImageDraw.Draw(im)
            y2 = H - f2.size - 40
        d.text((40 if left else (W - tw) / 2, y2), line2, font=f2, fill=(255, 255, 255),
               stroke_width=5, stroke_fill=(0, 0, 0))
    im.save(out, quality=92)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("headline")
    ap.add_argument("line2", nargs="?", default="")
    ap.add_argument("--plate", help="x0,y0,x1,y1 to blur, in source pixels")
    ap.add_argument("--bottom", action="store_true", help="second line at the bottom edge, clear of the face")
    ap.add_argument("--shade", type=float, default=1.0,
                    help="strength of the dark bands behind the text (0.5: lighter thumbnail; user 16.11.2026 found 1.0 too dark on interior shots)")
    ap.add_argument("--left", type=float, default=0.0,
                    help="left-align the text in this share of the width (0.6: clear of a face on the right); '|' in the headline breaks lines")
    a = ap.parse_args()
    make(a.src, a.out, a.headline, a.line2, tuple(int(v) for v in a.plate.split(",")) if a.plate else None, a.bottom, a.shade, a.left)
