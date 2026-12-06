#!/usr/bin/env python3
"""Draw the news poster for Saturday 5 December 2026.

Reads stories.json next to this file and renders a single 1024x1024 PNG
(poster.png) with a deterministic layout: masthead, stat strip, crypto
close band, region chips, three hero cards, ten medium cards, and the
numbered index of stories 14-60. No network, no randomness, no clock:
running it twice produces byte-identical output.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
W, H = 1024, 1024

PAPER = (250, 246, 236)
INK = (22, 26, 34)
NAVY = (13, 33, 55)
NAVY2 = (18, 49, 79)
RED = (200, 16, 46)
DARKRED = (138, 31, 45)
TEAL = (14, 124, 123)
GOLD = (166, 124, 0)
GREY = (90, 100, 114)
LIGHTGREY = (154, 163, 173)
CARD = (255, 255, 255)
BORDER = (216, 208, 188)
TINT = (232, 226, 210)
TINT_BLUE = (222, 232, 240)
TINT_RED = (244, 224, 226)
TINT_TEAL = (214, 235, 234)
TINT_GOLD = (243, 234, 205)

FONT_DIR = "/usr/share/fonts/truetype"
SERIF_B = os.path.join(FONT_DIR, "dejavu/DejaVuSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "dejavu/DejaVuSans.ttf")
SANS_B = os.path.join(FONT_DIR, "dejavu/DejaVuSans-Bold.ttf")
SANS_I = os.path.join(FONT_DIR, "liberation/LiberationSans-Italic.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(text, fnt, width, draw):
    """Greedy word wrap; returns a list of lines that fit `width`."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit(text, path, size, width, max_lines, draw, min_size=8):
    """Largest font size (down to min_size) whose wrap fits max_lines."""
    s = size
    while s > min_size:
        fnt = font(path, s)
        if len(wrap(text, fnt, width, draw)) <= max_lines:
            return fnt, wrap(text, fnt, width, draw)
        s -= 1
    fnt = font(path, min_size)
    return fnt, wrap(text, fnt, width, draw)


def text(draw, xy, s, fnt, fill, anchor="la"):
    draw.text(xy, s, font=fnt, fill=fill, anchor=anchor)


def rrect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline,
                           width=width)


def pill(draw, xy, s, fnt, bg, fg):
    """Small rounded label; xy is the top-left corner. Returns its width."""
    w = int(draw.textlength(s, font=fnt)) + 12
    h = fnt.size + 7
    rrect(draw, [xy[0], xy[1], xy[0] + w, xy[1] + h], h // 2, fill=bg)
    text(draw, (xy[0] + 6, xy[1] + 3), s, fnt, fg)
    return w


def tag_color(tag):
    if tag == "OFFICIAL":
        return TEAL
    if tag == "CLAIM":
        return GOLD
    return NAVY2


# ---------------------------------------------------------------- icons
def icon_chart(d, x0, y0, x1, y1, col):
    d.line([(x0 + 6, y1 - 8), (x1 - 6, y1 - 8)], fill=col, width=2)
    d.line([(x0 + 6, y1 - 8), (x0 + 6, y0 + 6)], fill=col, width=2)
    pts = [(x0 + 10, y0 + 12), (x0 + 22, y0 + 22), (x0 + 32, y0 + 16),
           (x0 + 44, y0 + 30), (x0 + 54, y1 - 14)]
    d.line(pts, fill=RED, width=4, joint="curve")
    d.polygon([(x0 + 54, y1 - 14), (x0 + 44, y1 - 16), (x0 + 52, y1 - 24)],
              fill=RED)


def icon_blast(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rx, ry = (x1 - x0) // 2 - 4, (y1 - y0) // 2 - 4
    pts = []
    for i in range(16):
        ang = 3.14159265 * i / 8.0
        r = (rx, ry) if i % 2 == 0 else (rx * 0.45, ry * 0.45)
        import math
        pts.append((cx + r[0] * math.cos(ang - 1.5708),
                    cy + r[1] * math.sin(ang - 1.5708)))
    d.polygon(pts, fill=(232, 148, 0))
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=RED)


def icon_jet(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.polygon([(cx + 26, cy), (cx - 18, cy - 12), (cx - 8, cy),
               (cx - 18, cy + 12)], fill=col)
    d.polygon([(cx - 6, cy - 4), (cx - 22, cy - 20), (cx - 16, cy - 2)],
              fill=col)
    d.polygon([(cx - 6, cy + 4), (cx - 22, cy + 20), (cx - 16, cy + 2)],
              fill=col)


def icon_plane(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.line([(cx - 24, cy), (cx + 24, cy)], fill=col, width=5)
    d.line([(cx, cy - 16), (cx + 4, cy + 14)], fill=col, width=4)
    d.line([(cx - 18, cy + 12), (cx + 20, cy - 4)], fill=col, width=3)


def icon_flag(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.line([(cx - 12, y0 + 6), (cx - 12, y1 - 6)], fill=col, width=3)
    for r in range(2):
        for c in range(3):
            if (r + c) % 2 == 0:
                d.rectangle([cx - 10 + c * 10, y0 + 8 + r * 9,
                             cx - 2 + c * 10, y0 + 16 + r * 9], fill=INK)
            else:
                d.rectangle([cx - 10 + c * 10, y0 + 8 + r * 9,
                             cx - 2 + c * 10, y0 + 16 + r * 9], fill=RED)


def icon_rocket(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.polygon([(cx, y0 + 4), (cx + 10, cy + 6), (cx + 6, cy + 16),
               (cx - 6, cy + 16), (cx - 10, cy + 6)], fill=col)
    d.polygon([(cx - 8, cy + 12), (cx - 18, cy + 24), (cx - 6, cy + 18)],
              fill=RED)
    d.polygon([(cx + 8, cy + 12), (cx + 18, cy + 24), (cx + 6, cy + 18)],
              fill=RED)
    d.polygon([(cx, cy + 18), (cx - 5, cy + 30), (cx + 5, cy + 30)],
              fill=(232, 148, 0))
    d.ellipse([cx - 4, cy - 2, cx + 4, cy + 6], fill=CARD)


def icon_gavel(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.line([(cx - 20, cy + 18), (cx + 20, cy - 18)], fill=col, width=5)
    d.line([(cx - 2, cy - 20), (cx + 18, cy - 2)], fill=col, width=9)
    d.line([(cx - 22, cy + 22), (cx + 22, cy + 22)], fill=col, width=3)


def icon_scales(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.line([(cx, y0 + 6), (cx, y1 - 8)], fill=col, width=3)
    d.line([(cx - 18, y0 + 12), (cx + 18, y0 + 12)], fill=col, width=3)
    d.polygon([(cx - 24, y0 + 14), (cx - 12, y0 + 14), (cx - 18, y0 + 26)],
              fill=col)
    d.polygon([(cx + 12, y0 + 14), (cx + 24, y0 + 14), (cx + 18, y0 + 26)],
              fill=col)
    d.line([(cx - 14, y1 - 8), (cx + 14, y1 - 8)], fill=col, width=3)


def icon_chip(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    for dx in (-18, -6, 6, 18):
        d.line([(cx + dx, y0 + 8), (cx + dx, y0 + 16)], fill=col, width=3)
        d.line([(cx + dx, y1 - 16), (cx + dx, y1 - 8)], fill=col, width=3)
    for dy in (-12, 0, 12):
        d.line([(x0 + 8, cy + dy), (x0 + 16, cy + dy)], fill=col, width=3)
        d.line([(x1 - 16, cy + dy), (x1 - 8, cy + dy)], fill=col, width=3)
    d.rectangle([cx - 16, cy - 14, cx + 16, cy + 14], fill=col)
    d.rectangle([cx - 7, cy - 6, cx + 7, cy + 6], fill=CARD)


def icon_globe(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=col, width=3)
    d.ellipse([cx - 9, cy - 20, cx + 9, cy + 20], outline=col, width=2)
    d.line([(cx - 20, cy), (cx + 20, cy)], fill=col, width=2)
    d.arc([cx - 20, cy - 10, cx + 20, cy + 10], 200, 340, fill=col, width=2)


def icon_waves(d, x0, y0, x1, y1, col):
    for k, yy in enumerate((y0 + 12, y0 + 24, y0 + 36)):
        d.arc([x0 + 6, yy - 8, x0 + 26, yy + 8], 180, 360, fill=col, width=3)
        d.arc([x0 + 28, yy - 8, x0 + 48, yy + 8], 180, 360, fill=col, width=3)


def icon_flame(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.polygon([(cx, y0 + 4), (cx + 12, cy - 2), (cx + 16, cy + 10),
               (cx + 8, y1 - 8), (cx - 8, y1 - 8), (cx - 16, cy + 10),
               (cx - 12, cy - 2)], fill=(232, 100, 0))
    d.polygon([(cx, cy + 2), (cx + 7, cy + 10), (cx, y1 - 12),
               (cx - 7, cy + 10)], fill=(255, 190, 0))


def icon_boat(d, x0, y0, x1, y1, col):
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.line([(cx, y0 + 8), (cx, cy + 8)], fill=col, width=3)
    d.polygon([(cx + 2, y0 + 10), (cx + 2, cy + 4), (cx + 20, cy + 4)],
              fill=col)
    d.polygon([(cx - 22, cy + 8), (cx + 24, cy + 8), (cx + 16, cy + 20),
               (cx - 14, cy + 20)], fill=col)


ICONS = {
    "chart": icon_chart, "blast": icon_blast, "jet": icon_jet,
    "plane": icon_plane, "flag": icon_flag, "rocket": icon_rocket,
    "gavel": icon_gavel, "scales": icon_scales, "chip": icon_chip,
    "globe": icon_globe, "waves": icon_waves, "flame": icon_flame,
    "boat": icon_boat,
}

REGIONS = ["EAST ASIA", "SOUTHEAST ASIA", "SOUTH ASIA", "AFRICA",
           "LATIN AMERICA", "OCEANIA", "EUROPE", "MIDDLE EAST",
           "NORTH AMERICA", "GLOBAL"]


def main():
    with open(os.path.join(ROOT, "stories.json"), encoding="utf-8") as fh:
        data = json.load(fh)

    all_stories = data["hero"] + data["medium"] + data["also"]
    assert len(all_stories) == 60, len(all_stories)
    counts = {r: 0 for r in REGIONS}
    for s in all_stories:
        counts[s["region"]] += 1

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    M = 28  # side margin

    # ---- top bar
    d.rectangle([0, 0, W, 34], fill=NAVY)
    text(d, (M, 9), data["kicker"], font(SANS_B, 13), CARD)
    right = "60 STORIES · 10 REGIONS · EVERY ONE DATED " + data["date_short"]
    text(d, (W - M, 9), right, font(SANS_B, 13), CARD, anchor="ra")

    # ---- title
    text(d, (M, 42), data["title"], font(SERIF_B, 56), INK)
    d.rectangle([M, 106, W - M, 110], fill=RED)

    # ---- subhead
    text(d, (M, 116), data["subhead"], font(SANS_I, 15), DARKRED)

    # ---- stat strip: six big numbers
    stats = data["stats"]
    cell_w = (W - 2 * M) // 6
    y0, y1 = 136, 192
    for i, st in enumerate(stats):
        x = M + i * cell_w
        if i:
            d.line([(x, y0 + 6), (x, y1 - 6)], fill=BORDER, width=1)
        vfnt, _ = fit(st["value"], SANS_B, 27, cell_w - 16, 1, d)
        text(d, (x + cell_w // 2, y0 + 4), st["value"], vfnt, RED,
             anchor="ma")
        lfnt, lines = fit(st["label"], SANS, 11, cell_w - 16, 2, d)
        for j, ln in enumerate(lines):
            text(d, (x + cell_w // 2, y0 + 34 + j * 13), ln, lfnt, GREY,
                 anchor="ma")

    # ---- crypto close band
    d.rectangle([0, 198, W, 228], fill=NAVY)
    mfnt, _ = fit(data["markets"], SANS_B, 14, W - 2 * M, 1, d)
    text(d, (W // 2, 206), data["markets"], mfnt, CARD, anchor="ma")

    # ---- region chips
    chip_font = font(SANS_B, 11)
    chips = [(r, counts[r]) for r in REGIONS]
    total_w = sum(int(d.textlength("%s %d" % (r, c), font=chip_font)) + 14
                  for r, c in chips) + 9 * 8
    while total_w > W - 2 * M and chip_font.size > 8:
        chip_font = font(SANS_B, chip_font.size - 1)
        total_w = sum(int(d.textlength("%s %d" % (r, c), font=chip_font)) + 14
                      for r, c in chips) + 9 * 8
    x = M
    for r, c in chips:
        label = "%s %d" % (r, c)
        w = int(d.textlength(label, font=chip_font)) + 14
        bg = NAVY2 if c else (214, 218, 222)
        fg = CARD if c else GREY
        rrect(d, [x, 234, x + w, 254], 10, fill=bg)
        text(d, (x + 7, 237), label, chip_font, fg)
        x += w + 8

    # ---- hero cards (1-3)
    hero_y, hero_h = 262, 222
    hero_w = (W - 2 * M - 2 * 14) // 3
    tints = [TINT_RED, TINT_BLUE, TINT_TEAL]
    for i, s in enumerate(data["hero"]):
        x = M + i * (hero_w + 14)
        rrect(d, [x, hero_y, x + hero_w, hero_y + hero_h], 6, fill=CARD,
              outline=BORDER)
        rrect(d, [x, hero_y, x + hero_w, hero_y + 70], 6, fill=tints[i])
        d.rectangle([x, hero_y + 58, x + hero_w, hero_y + 70], fill=tints[i])
        ICONS[s["icon"]](d, x + 16, hero_y + 10, x + 68, hero_y + 62, INK)
        badge = font(SANS_B, 15)
        d.ellipse([x + hero_w - 40, hero_y + 12, x + hero_w - 12,
                   hero_y + 40], fill=RED)
        text(d, (x + hero_w - 26, hero_y + 15), str(s["n"]), badge, CARD,
             anchor="ma")
        tag_fnt = font(SANS_B, 9)
        tag_w = int(d.textlength(s["tag"], font=tag_fnt)) + 12
        pill(d, (x + hero_w - 12 - tag_w, hero_y + 46), s["tag"], tag_fnt,
             tag_color(s["tag"]), CARD)
        cy = hero_y + 80
        text(d, (x + 12, cy), s["place"], font(SANS_B, 10), RED)
        hfnt, hlines = fit(s["headline"], SANS_B, 19, hero_w - 24, 3, d)
        yy = cy + 16
        for ln in hlines[:3]:
            text(d, (x + 12, yy), ln, hfnt, INK)
            yy += hfnt.size + 4
        bfnt, blines = fit(s["body"], SANS, 13, hero_w - 24, 2, d)
        yy += 2
        for ln in blines[:2]:
            text(d, (x + 12, yy), ln, bfnt, (52, 58, 68))
            yy += bfnt.size + 3
        text(d, (x + 12, hero_y + hero_h - 16), s["source"],
             font(SANS_I, 10), GREY)

    # ---- medium cards (4-13): 2 rows x 5
    med_y, med_h = 490, 124
    med_w = (W - 2 * M - 4 * 10) // 5
    for row in range(2):
        for col in range(5):
            s = data["medium"][row * 5 + col]
            x = M + col * (med_w + 10)
            y = med_y + row * (med_h + 10)
            rrect(d, [x, y, x + med_w, y + med_h], 5, fill=CARD,
                  outline=BORDER)
            rrect(d, [x, y, x + med_w, y + 32], 5, fill=TINT)
            d.rectangle([x, y + 22, x + med_w, y + 32], fill=TINT)
            ICONS[s["icon"]](d, x + 8, y + 3, x + 32, y + 29, INK)
            badge = font(SANS_B, 12)
            d.ellipse([x + med_w - 30, y + 5, x + med_w - 8, y + 27],
                      fill=RED)
            text(d, (x + med_w - 19, y + 7), str(s["n"]), badge, CARD,
                 anchor="ma")
            tag_fnt = font(SANS_B, 8)
            tag_w = int(d.textlength(s["tag"], font=tag_fnt)) + 12
            pill(d, (x + med_w - 38 - tag_w, y + 7), s["tag"], tag_fnt,
                 tag_color(s["tag"]), CARD)
            cy = y + 36
            text(d, (x + 10, cy), s["place"], font(SANS_B, 9), RED)
            hfnt, hlines = fit(s["headline"], SANS_B, 13, med_w - 20, 2, d)
            yy = cy + 12
            for ln in hlines[:2]:
                text(d, (x + 10, yy), ln, hfnt, INK)
                yy += hfnt.size + 2
            bfnt, blines = fit(s["body"], SANS, 11, med_w - 20, 2, d)
            yy += 1
            for ln in blines[:2]:
                text(d, (x + 10, yy), ln, bfnt, (52, 58, 68))
                yy += bfnt.size + 2
            text(d, (x + 10, y + med_h - 13), s["source"],
                 font(SANS_I, 9), GREY)

    # ---- also on saturday: stories 14-60 in three columns
    sec_y = 756
    d.rectangle([0, sec_y, W, sec_y + 24], fill=NAVY)
    text(d, (M, sec_y + 5), "ALSO ON SATURDAY — STORIES 14–60",
         font(SANS_B, 13), CARD)
    text(d, (W - M, sec_y + 5), "every line dated Saturday 5 Dec 2026",
         font(SANS_I, 12), CARD, anchor="ra")
    col_w = (W - 2 * M - 2 * 16) // 3
    lfnt = font(SANS, 11)
    nfnt = font(SANS_B, 11)
    rows = 16
    for ci in range(3):
        chunk = data["also"][ci * rows:(ci + 1) * rows]
        x = M + ci * (col_w + 16)
        for ri, s in enumerate(chunk):
            yy = sec_y + 30 + ri * 12
            text(d, (x, yy), "%d" % s["n"], nfnt, RED)
            text(d, (x + 24, yy), s["text"], lfnt, INK)

    # ---- footer
    fy = 992
    d.line([(M, fy), (W - M, fy)], fill=BORDER, width=1)
    cov = "Coverage: " + " · ".join(
        "%s %d" % (r.title(), counts[r]) for r in REGIONS if counts[r])
    text(d, (M, fy + 5), cov, font(SANS, 10), GREY)
    text(d, (M, fy + 17),
         "HOW SURE — OFFICIAL: on the record · REPORTED: wires/outlets · "
         "DATE CHECK: left out anything first reported on another day.",
         font(SANS_B, 10), INK)

    out = os.path.join(ROOT, "poster.png")
    img.save(out, "PNG", optimize=True)
    size = os.path.getsize(out)
    assert img.size == (1024, 1024)
    assert size <= 1048576, size
    print("poster.png: %d bytes, 1024x1024" % size)


if __name__ == "__main__":
    main()
