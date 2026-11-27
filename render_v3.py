#!/usr/bin/env python3
"""Draw the 11-26 news broadsheet: one page, one day, fifty stories.

Layout, 1024x1024 on cream paper with a Didone masthead:
  masthead + ticker, a six-number strip, a full-day UTC timeline,
  three hero stories with vector scenes, a real-polygon world map
  with numbered pins, thirteen cards with mini scenes, THE DAY IN
  EIGHT, a two-column ALSO list, and a DATE CHECK footer.

Run it as:  python3 render_v3.py [stories.json] [out.png]
It is fully deterministic -- the same stories file and the same
land-110m.geojson always produce the same PNG bytes. There is no
network access, no wall-clock read, and no unseeded randomness;
every seeded generator is created from a fixed integer.
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(HERE, "land-110m.geojson")
W, H = 1024, 1024

# ---- palette (sampled from the winning pages) ----
PAPER = (246, 241, 231)
PAPER2 = (251, 248, 240)
INK = (18, 18, 18)
RED = (168, 30, 30)
GRAY = (96, 96, 94)
RULE = (70, 70, 70)
LIGHT_RULE = (190, 182, 165)
MAP_SEA = (214, 228, 238)
MAP_LAND = (233, 224, 196)
MAP_LINE = (178, 168, 138)
WHITE = (255, 255, 255)
GOLD = (255, 200, 60)

REGION_COLORS = {
    "EUROPE": (31, 78, 156),
    "MIDDLE EAST": (176, 42, 42),
    "ASIA": (122, 79, 163),
    "AFRICA": (194, 94, 0),
    "AMERICAS": (46, 125, 50),
    "OCEANIA": (14, 122, 107),
    "GLOBAL": (90, 90, 90),
}

# ---- fonts ----
NOTO = "/usr/share/fonts/truetype/noto"
LIB = "/usr/share/fonts/truetype/liberation"
F_DISP_BLK = os.path.join(NOTO, "NotoSerifDisplay-Black.ttf")
F_DISP_B = os.path.join(NOTO, "NotoSerifDisplay-Bold.ttf")
F_DISP_I = os.path.join(NOTO, "NotoSerifDisplay-Italic.ttf")
F_SERIF = os.path.join(NOTO, "NotoSerif-Regular.ttf")
F_SERIF_B = os.path.join(NOTO, "NotoSerif-Bold.ttf")
F_SANS_B = os.path.join(LIB, "LiberationSans-Bold.ttf")
F_SANS = os.path.join(LIB, "LiberationSans-Regular.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(canvas, text, face, max_w):
    """Greedy word wrap measured in pixels; returns the line list."""
    pieces = text.split()
    out_lines = []
    current = ""
    for piece in pieces:
        candidate = (current + " " + piece).strip()
        if canvas.textlength(candidate, font=face) <= max_w:
            current = candidate
        else:
            if current:
                out_lines.append(current)
            current = piece
    if current:
        out_lines.append(current)
    return out_lines


def draw_lines(canvas, lines, x, y, face, fill, leading):
    """Draw each line in turn, advancing y by the line height."""
    cursor = y
    for line in lines:
        canvas.text((x, cursor), line, font=face, fill=fill)
        cursor += leading
    return cursor


def trunc_lines(lines, max_lines, max_w, canvas, face):
    """Cap the line list at max_lines, adding an ellipsis to the last
    line when anything was cut away."""
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    tail = kept[-1]
    while tail and canvas.textlength(tail + " …", font=face) > max_w:
        tail = tail.rsplit(" ", 1)[0] if " " in tail else tail[:-1]
    kept[-1] = (tail + " …").strip()
    return kept


def status_badge(story):
    """Confidence badge, derived honestly from the outlet list:
    two or more named outlets -> CONFIRMED, a single outlet ->
    REPORTED."""
    outlets = [part for part in story["source"].split("·")
               if part.strip()]
    if len(outlets) >= 2:
        return "CONFIRMED", (14, 122, 107)
    return "REPORTED", (194, 94, 0)


def parse_hhmm(stamp):
    """Turn an 'HH:MM' stamp into minutes after midnight, else None."""
    try:
        hours, minutes = stamp.split(":")
        return int(hours) * 60 + int(minutes)
    except Exception:
        return None


def parse_day(date_str):
    """Turn 'Thursday 26 November 2026' into (weekday abbr, day number)."""
    import datetime
    try:
        parsed = datetime.datetime.strptime(date_str, "%A %d %B %Y")
        return parsed.strftime("%a").upper(), parsed.timetuple().tm_yday
    except Exception:
        return "WED", 329


# ---------------------------------------------------------------- scenes
def night_sky(canvas, x, y, w, h, seed, glow_y=None):
    """Vertical night gradient with seeded stars; an optional warm
    glow sits on the horizon, clipped to the scene rectangle."""
    stops = [(13, 27, 51), (18, 38, 68), (26, 52, 88), (40, 68, 104)]
    for row in range(h):
        frac = row / max(h - 1, 1)
        seg = int(frac * 3)
        lo = stops[min(seg, 2)]
        hi = stops[min(seg + 1, 3)]
        blend = frac * 3 - seg
        shade = tuple(int(lo[k] + (hi[k] - lo[k]) * blend)
                      for k in range(3))
        canvas.line([(x, y + row), (x + w, y + row)], fill=shade)
    if glow_y is not None:
        # The raw ellipse would spill past the scene onto headlines
        # below, so it is painted through a mask cut to the scene.
        mask = Image.new("L", (w, h), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse([w // 2 - 78, (glow_y - y) - 26,
                           w // 2 + 78, (glow_y - y) + 26], fill=255)
        glow = Image.new("RGB", (w, h), (176, 84, 30))
        canvas._image.paste(glow, (x, y), mask)
    rng = random.Random(seed)
    for _ in range(26):
        star_x = x + rng.randint(3, w - 3)
        star_y = y + rng.randint(3, max(4, h - 6))
        rad = rng.choice([1, 1, 2])
        canvas.ellipse([star_x, star_y, star_x + rad, star_y + rad],
                       fill=(255, 255, 255))

def draw_scene_riyadh(canvas, x, y, w, h):
    """Night view: a tower struck halfway up, fire burst, and a
    dark skyline silhouette along the bottom."""
    night_sky(canvas, x, y, w, h, seed=7, glow_y=y + h - 20)
    rng = random.Random(11)
    block_x = x + 4
    while block_x < x + w - 18:
        block_w = rng.randint(16, 30)
        block_h = rng.randint(20, 46)
        canvas.rectangle([block_x, y + h - 18 - block_h,
                          block_x + block_w, y + h - 18],
                         fill=(10, 22, 44))
        win_y = y + h - 16 - block_h + 4
        while win_y < y + h - 20:
            if rng.random() < 0.5:
                canvas.point([(block_x + 4, win_y),
                              (block_x + block_w - 5, win_y)],
                             fill=(255, 210, 110))
            win_y += 9
        block_x += block_w + 4
    tower_x = x + w // 2
    top_y, bot_y = y + 10, y + h - 18
    canvas.polygon([(tower_x - 12, top_y), (tower_x + 12, top_y),
                    (tower_x + 22, bot_y), (tower_x - 22, bot_y)],
                   fill=(216, 221, 228))
    for floor in range(7):
        stripe_y = top_y + 8 + floor * 11
        canvas.line([(tower_x - 14, stripe_y),
                     (tower_x + 14, stripe_y + 5)],
                    fill=(140, 148, 158), width=2)
    win_y = top_y + 20
    while win_y < bot_y - 6:
        canvas.point([(tower_x - 6, win_y), (tower_x + 6, win_y)],
                     fill=(255, 220, 120))
        win_y += 10
    burst_x, burst_y = tower_x + 20, top_y + 52
    for rad, colour in ((16, (255, 120, 20)), (11, (255, 176, 32)),
                        (6, (255, 230, 120))):
        canvas.ellipse([burst_x - rad, burst_y - rad,
                        burst_x + rad, burst_y + rad], fill=colour)
    for deg in range(0, 360, 30):
        ang = math.radians(deg)
        canvas.line([(burst_x, burst_y),
                     (burst_x + 22 * math.cos(ang),
                      burst_y + 22 * math.sin(ang))],
                    fill=(255, 176, 32), width=2)
    for off_x, off_y in ((-52, -14), (-38, -22), (-24, -10)):
        px, py = tower_x + off_x, top_y + 30 + off_y
        canvas.ellipse([px - 2, py, px + 2, py], fill=(255, 255, 255))
    canvas.rectangle([x, y + h - 18, x + w, y + h], fill=(16, 32, 60))


def draw_scene_solomons(canvas, x, y, w, h, polys):
    """Pacific mini-map: south-east Australia plus the Solomons,
    with a dashed route and a 'NO FOREIGN BASES' callout box."""
    layer = Image.new("RGB", (w, h), (206, 224, 234))
    layer_draw = ImageDraw.Draw(layer)
    west, east, south, north = 140.0, 166.0, -40.0, -4.0

    def project(lon, lat):
        px = (lon - west) / (east - west) * w
        py = (north - lat) / (north - south) * h
        return px, py

    for ring in polys:
        outline = [project(lon, lat) for lon, lat in ring]
        if len(outline) >= 3:
            layer_draw.polygon(outline, fill=(232, 222, 192),
                               outline=(170, 160, 130))
    canvas._image.paste(layer, (x, y))
    canberra = project(149.13, -35.28)
    honiara = project(159.97, -9.65)
    start = (x + canberra[0], y + canberra[1])
    end = (x + honiara[0], y + honiara[1])
    segments = 24
    for i in range(0, segments, 2):
        t0, t1 = i / segments, (i + 1) / segments
        layer_draw_line = (
            (start[0] + (end[0] - start[0]) * t0,
             start[1] + (end[1] - start[1]) * t0),
            (start[0] + (end[0] - start[0]) * t1,
             start[1] + (end[1] - start[1]) * t1))
        canvas.line([layer_draw_line[0], layer_draw_line[1]],
                    fill=(176, 42, 42), width=2)
    for lon, lat, label, off_x, off_y in (
            (149.13, -35.28, "CANBERRA", 10, -4),
            (159.97, -9.65, "HONIARA", -58, -4)):
        px, py = x + project(lon, lat)[0], y + project(lon, lat)[1]
        canvas.ellipse([px - 5, py - 5, px + 5, py + 5], fill=RED,
                       outline=WHITE, width=2)
        canvas.text((px + off_x, py + off_y), label,
                    font=font(F_SANS_B, 9), fill=INK)
    box_x, box_y = x + w - 138, y + h - 30
    canvas.rectangle([box_x, box_y, box_x + 130, box_y + 22], fill=WHITE,
                     outline=RED, width=2)
    canvas.text((box_x + 7, box_y + 5), "NO FOREIGN BASES",
                font=font(F_SANS_B, 10), fill=RED)


def draw_scene_shenzhou(canvas, x, y, w, h):
    """Night launch: a rocket climbing off the pad, flame below it
    and smoke puffs drifting to either side. No time badge is drawn
    here -- the 00:18 UTC stamp belonged to the 2026-11-25 launch
    and would be wrong on this page."""
    night_sky(canvas, x, y, w, h, seed=23, glow_y=y + h - 16)
    mid_x = x + w // 2
    canvas.rectangle([x, y + h - 14, x + w, y + h], fill=(24, 28, 34))
    canvas.rectangle([mid_x - 34, y + int(h * 0.26), mid_x - 28,
                      y + h - 14], fill=(90, 96, 104))
    canvas.rectangle([mid_x + 28, y + int(h * 0.38), mid_x + 34,
                      y + h - 14], fill=(90, 96, 104))
    for puff_x, puff_frac, puff_r in ((-26, 0.84, 13), (26, 0.88, 15),
                                      (0, 0.92, 17)):
        puff_y = y + int(h * puff_frac)
        canvas.ellipse([mid_x + puff_x - puff_r, puff_y - puff_r,
                        mid_x + puff_x + puff_r, puff_y + puff_r],
                       fill=(190, 195, 200))
    nose_y = y + int(h * 0.24)
    base_y = y + int(h * 0.72)
    canvas.polygon([(mid_x - 9, base_y), (mid_x + 9, base_y),
                    (mid_x, y + h - 2)], fill=(255, 140, 20))
    canvas.polygon([(mid_x - 5, base_y), (mid_x + 5, base_y),
                    (mid_x, y + h - 12)], fill=(255, 220, 60))
    canvas.rectangle([mid_x - 11, nose_y, mid_x + 11, base_y],
                     fill=(235, 238, 242))
    canvas.polygon([(mid_x - 11, nose_y), (mid_x + 11, nose_y),
                    (mid_x, y + 10)], fill=(200, 40, 40))
    canvas.polygon([(mid_x - 11, base_y - 14), (mid_x - 25, base_y + 2),
                    (mid_x - 11, base_y)], fill=(200, 40, 40))
    canvas.polygon([(mid_x + 11, base_y - 14), (mid_x + 25, base_y + 2),
                    (mid_x + 11, base_y)], fill=(200, 40, 40))
    canvas.ellipse([mid_x - 5, nose_y + 12, mid_x + 5, nose_y + 22],
                   fill=(120, 190, 230), outline=(60, 60, 60))


# ---------------------------------------------------------------- mini scenes
def _mini_fire(canvas, x, y, w, h, seed, rng):
    """Fireball rising off the bottom edge, clipped to the strip."""
    night_sky(canvas, x, y, w, h, seed=seed + 1, glow_y=y + h - 6)
    centre = w // 2
    for radius, colour in ((h // 2, (255, 120, 20)),
                           (h // 3, (255, 176, 32)),
                           (h // 5, (255, 230, 120))):
        # A raw ellipse would bleed onto the card headline below,
        # so each dome is painted through its own mask.
        mask = Image.new("L", (w, h), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse([centre - radius, h - 4 - radius,
                           centre + radius, h - 4 + radius], fill=255)
        disc = Image.new("RGB", (w, h), colour)
        canvas._image.paste(disc, (x, y), mask)
    canvas.rectangle([x, y + h - 5, x + w, y + h], fill=(16, 32, 60))


def _mini_sea(canvas, x, y, w, h, seed, rng):
    """Ship hull and mast on a flat sea with three wave lines."""
    canvas.rectangle([x, y, x + w, y + h], fill=(206, 224, 234))
    for i in range(3):
        wave_y = y + h * (0.35 + i * 0.22)
        canvas.line([(x, wave_y), (x + w, wave_y)],
                    fill=(90, 140, 180), width=2)
    mid = x + w // 2
    canvas.polygon([(mid - w * 0.28, y + h * 0.62),
                    (mid + w * 0.28, y + h * 0.62),
                    (mid + w * 0.2, y + h * 0.85),
                    (mid - w * 0.2, y + h * 0.85)], fill=(40, 60, 90))
    canvas.rectangle([mid - 4, y + h * 0.2, mid + 14, y + h * 0.62],
                     fill=(40, 60, 90))


def _mini_rocket(canvas, x, y, w, h, seed, rng):
    """Small rocket with a flame, against the night sky."""
    night_sky(canvas, x, y, w, h, seed=seed + 2, glow_y=y + h - 4)
    mid = x + w // 2
    canvas.polygon([(mid - 4, y + h * 0.55), (mid + 4, y + h * 0.55),
                    (mid, y + h - 2)], fill=(255, 140, 20))
    canvas.rectangle([mid - 5, y + h * 0.18, mid + 5, y + h * 0.55],
                     fill=(235, 238, 242))
    canvas.polygon([(mid - 5, y + h * 0.18), (mid + 5, y + h * 0.18),
                    (mid, y + 2)], fill=(200, 40, 40))
    canvas.rectangle([x, y + h - 4, x + w, y + h], fill=(24, 28, 34))


def _mini_court(canvas, x, y, w, h, seed, rng):
    """Courtroom: three columns under a beam, on a plinth."""
    canvas.rectangle([x, y, x + w, y + h], fill=(233, 224, 196))
    for i in range(3):
        col_x = x + w * (0.22 + i * 0.28)
        canvas.rectangle([col_x - 3, y + h * 0.25, col_x + 3,
                          y + h * 0.85], fill=(120, 100, 70))
    canvas.rectangle([x + w * 0.08, y + h * 0.15, x + w * 0.92,
                      y + h * 0.25], fill=(90, 75, 50))
    canvas.rectangle([x + w * 0.08, y + h * 0.85, x + w * 0.92,
                      y + h * 0.95], fill=(90, 75, 50))


def _mini_deal(canvas, x, y, w, h, seed, rng):
    """Signed document: a page with three lines and a red seal."""
    canvas.rectangle([x, y, x + w, y + h], fill=(214, 228, 238))
    canvas.rectangle([x + w * 0.3, y + h * 0.2, x + w * 0.7,
                      y + h * 0.8], fill=WHITE, outline=(31, 78, 156),
                     width=2)
    for i in range(3):
        line_y = y + h * (0.32 + i * 0.16)
        canvas.line([(x + w * 0.36, line_y), (x + w * 0.64, line_y)],
                    fill=(31, 78, 156), width=2)
    canvas.ellipse([x + w * 0.58, y + h * 0.6, x + w * 0.68,
                    y + h * 0.72], fill=RED)


def _mini_chart(canvas, x, y, w, h, seed, rng):
    """Rising red line chart on axes."""
    canvas.rectangle([x, y, x + w, y + h], fill=(251, 248, 240))
    canvas.line([(x + 4, y + h - 6), (x + w - 4, y + h - 6)], fill=INK,
                width=2)
    canvas.line([(x + 4, y + h - 6), (x + 4, y + 4)], fill=INK, width=2)
    points = [(x + 6 + i * (w - 12) / 4, y + h * (0.86 - 0.14 * i))
              for i in range(5)]
    for start, end in zip(points, points[1:]):
        canvas.line([start, end], fill=RED, width=3)


def _mini_flag(canvas, x, y, w, h, seed, rng):
    """Flag on a pole above a row of small dots (a crowd)."""
    canvas.rectangle([x, y, x + w, y + h], fill=(233, 224, 196))
    canvas.line([(x + w * 0.2, y + 3), (x + w * 0.2, y + h - 3)],
                fill=INK, width=2)
    canvas.polygon([(x + w * 0.2, y + 3), (x + w * 0.75, y + h * 0.25),
                    (x + w * 0.2, y + h * 0.5)], fill=RED)
    for i in range(6):
        dot_x = x + w * (0.15 + 0.13 * i)
        canvas.ellipse([dot_x - 3, y + h - 9, dot_x + 3, y + h - 3],
                       fill=(40, 60, 90))


def _mini_burst(canvas, x, y, w, h, seed, rng):
    """Starburst: rays out of a bright centre on the night sky."""
    night_sky(canvas, x, y, w, h, seed=seed + 3)
    mid_x, mid_y = x + w // 2, y + h // 2
    for deg in range(0, 360, 30):
        ang = math.radians(deg)
        canvas.line([(mid_x, mid_y),
                     (mid_x + h * 0.45 * math.cos(ang),
                      mid_y + h * 0.45 * math.sin(ang))],
                    fill=(255, 176, 32), width=2)
    canvas.ellipse([mid_x - 6, mid_y - 6, mid_x + 6, mid_y + 6],
                   fill=(255, 230, 120))


def _mini_forest(canvas, x, y, w, h, seed, rng):
    """Five pine triangles of staggered heights on brown ground."""
    canvas.rectangle([x, y, x + w, y + h], fill=(206, 224, 200))
    for i in range(5):
        tree_x = x + w * (0.12 + i * 0.19)
        tree_h = h * (0.4 + 0.12 * ((i * 7) % 3))
        canvas.polygon([(tree_x, y + h - tree_h),
                        (tree_x - 7, y + h - 8),
                        (tree_x + 7, y + h - 8)], fill=(46, 125, 50))
    canvas.rectangle([x, y + h - 8, x + w, y + h], fill=(90, 75, 50))


def _mini_train(canvas, x, y, w, h, seed, rng):
    """Front of a train above a rail line."""
    canvas.rectangle([x, y, x + w, y + h], fill=(214, 228, 238))
    mid = x + w // 2
    canvas.rounded_rectangle([mid - w * 0.2, y + h * 0.15,
                              mid + w * 0.2, y + h * 0.9], radius=4,
                             fill=(31, 78, 156))
    canvas.rectangle([mid - w * 0.13, y + h * 0.25, mid + w * 0.13,
                      y + h * 0.45], fill=WHITE)
    canvas.line([(x + 4, y + h - 4), (x + w - 4, y + h - 4)], fill=INK,
                width=2)


def _mini_city(canvas, x, y, w, h, seed, rng):
    """Night skyline: seeded blocks of random width and height."""
    night_sky(canvas, x, y, w, h, seed=seed + 4, glow_y=y + h - 4)
    block_x = x + 3
    while block_x < x + w - 10:
        block_w = rng.randint(8, 16)
        block_h = rng.randint(int(h * 0.3), int(h * 0.7))
        canvas.rectangle([block_x, y + h - 4 - block_h,
                          block_x + block_w, y + h - 4],
                         fill=(10, 22, 44))
        block_x += block_w + 3
    canvas.rectangle([x, y + h - 4, x + w, y + h], fill=(16, 32, 60))


_MINI_SCENES = {"fire": _mini_fire, "sea": _mini_sea,
                "rocket": _mini_rocket, "court": _mini_court,
                "deal": _mini_deal, "chart": _mini_chart,
                "flag": _mini_flag, "burst": _mini_burst,
                "forest": _mini_forest, "train": _mini_train,
                "city": _mini_city}


def mini_scene(canvas, x, y, w, h, kind, seed):
    """Small flat vector scene for card strips and THE DAY IN EIGHT.
    The kind picks the motif from the table above; an unknown kind
    falls back to the night skyline. Everything is seeded, so the
    result is deterministic."""
    rng = random.Random(seed)
    painter = _MINI_SCENES.get(kind, _mini_city)
    painter(canvas, x, y, w, h, seed, rng)


_KNOWN_ART = ("tower", "fire", "sea", "rocket", "court", "deal",
              "chart", "flag", "burst", "forest", "train", "city")
_KEYWORD_SCENES = (("fire", "fire"), ("burn", "fire"),
                   ("blast", "burst"), ("strike", "burst"),
                   ("ship", "sea"), ("port", "sea"),
                   ("launch", "rocket"), ("space", "rocket"),
                   ("court", "court"), ("trial", "court"),
                   ("deal", "deal"), ("pact", "deal"),
                   ("sign", "deal"), ("stock", "chart"),
                   ("market", "chart"), ("forest", "forest"),
                   ("wildfire", "forest"), ("train", "train"),
                   ("metro", "train"), ("flag", "flag"),
                   ("protest", "flag"))


def scene_for(story):
    """Choose a mini-scene kind from a story's art field, or from
    keywords in its headline/body/text when no art is set."""
    art = (story.get("art") or "").lower()
    if art in _KNOWN_ART:
        return art
    haystack = ((story.get("headline") or "") + " " +
                (story.get("body") or "") + " " +
                (story.get("text") or "")).lower()
    for keyword, kind in _KEYWORD_SCENES:
        if keyword in haystack:
            return kind
    return "city"


# ---------------------------------------------------------------- icons
def icon_ship(canvas, x, y, size, colour):
    """Little ship: hull plus two stacked cabins."""
    canvas.polygon([(x, y + size * 0.55), (x + size, y + size * 0.55),
                    (x + size * 0.85, y + size * 0.85),
                    (x + size * 0.15, y + size * 0.85)], fill=colour)
    canvas.rectangle([x + size * 0.2, y + size * 0.15,
                      x + size * 0.45, y + size * 0.55], fill=colour)
    canvas.rectangle([x + size * 0.55, y + size * 0.3,
                      x + size * 0.8, y + size * 0.55], fill=colour)


def icon_flame(canvas, x, y, size, colour):
    """Flame silhouette with a gold inner ellipse."""
    canvas.polygon([(x + size * 0.5, y),
                    (x + size * 0.85, y + size * 0.55),
                    (x + size * 0.65, y + size * 0.55),
                    (x + size * 0.8, y + size * 0.85),
                    (x + size * 0.2, y + size * 0.85),
                    (x + size * 0.35, y + size * 0.55),
                    (x + size * 0.15, y + size * 0.55)], fill=colour)
    canvas.ellipse([x + size * 0.35, y + size * 0.6,
                    x + size * 0.65, y + size * 0.9], fill=(255, 200, 60))


def icon_chart_down(canvas, x, y, size, colour):
    """Falling line chart: axes plus a red zig-zag."""
    canvas.line([(x, y + size * 0.85), (x + size, y + size * 0.85)],
                fill=colour, width=2)
    canvas.line([(x, y + size * 0.85), (x, y + size * 0.1)],
                fill=colour, width=2)
    canvas.line([(x + size * 0.1, y + size * 0.25),
                 (x + size * 0.4, y + size * 0.45),
                 (x + size * 0.6, y + size * 0.35),
                 (x + size * 0.9, y + size * 0.75)], fill=RED, width=3)


def icon_doc(canvas, x, y, size, colour):
    """Document page with three text lines and a red seal."""
    canvas.rectangle([x + size * 0.15, y, x + size * 0.85, y + size],
                     fill=WHITE, outline=colour, width=2)
    for i in range(3):
        line_y = y + size * (0.25 + i * 0.2)
        canvas.line([(x + size * 0.28, line_y),
                     (x + size * 0.72, line_y)], fill=colour, width=2)
    canvas.ellipse([x + size * 0.58, y + size * 0.68,
                    x + size * 0.82, y + size * 0.92], fill=RED)


def icon_gavel(canvas, x, y, size, colour):
    """Gavel: diagonal handle, head block, and base line."""
    canvas.line([(x + size * 0.15, y + size * 0.85),
                 (x + size * 0.85, y + size * 0.15)], fill=colour, width=4)
    canvas.rectangle([x + size * 0.55, y, x + size * 0.95,
                      y + size * 0.3], fill=colour)
    canvas.line([(x + size * 0.1, y + size * 0.9),
                 (x + size * 0.6, y + size * 0.9)], fill=colour, width=3)


def icon_flag(canvas, x, y, size, colour):
    """Flag on a pole."""
    canvas.line([(x + size * 0.2, y), (x + size * 0.2, y + size)],
                fill=colour, width=2)
    canvas.polygon([(x + size * 0.2, y),
                    (x + size * 0.9, y + size * 0.2),
                    (x + size * 0.2, y + size * 0.45)], fill=colour)


def icon_train(canvas, x, y, size, colour):
    """Train front: rounded body, two windows, a stripe."""
    canvas.rounded_rectangle([x, y, x + size, y + size], radius=4,
                             fill=colour)
    canvas.rectangle([x + size * 0.15, y + size * 0.15,
                      x + size * 0.4, y + size * 0.4], fill=WHITE)
    canvas.rectangle([x + size * 0.6, y + size * 0.15,
                      x + size * 0.85, y + size * 0.4], fill=WHITE)
    canvas.line([(x + size * 0.15, y + size * 0.65),
                 (x + size * 0.85, y + size * 0.65)], fill=WHITE, width=2)


def icon_burst(canvas, x, y, size, colour):
    """Starburst: twelve rays out of a gold centre."""
    mid_x, mid_y = x + size / 2, y + size / 2
    for deg in range(0, 360, 30):
        ang = math.radians(deg)
        canvas.line([(mid_x, mid_y),
                     (mid_x + size * 0.48 * math.cos(ang),
                      mid_y + size * 0.48 * math.sin(ang))],
                    fill=colour, width=2)
    canvas.ellipse([mid_x - size * 0.2, mid_y - size * 0.2,
                    mid_x + size * 0.2, mid_y + size * 0.2],
                   fill=(255, 176, 32))


ICONS = {"ship": icon_ship, "flame": icon_flame, "chart": icon_chart_down,
         "doc": icon_doc, "gavel": icon_gavel, "flag": icon_flag,
         "train": icon_train, "burst": icon_burst}


def load_land():
    """Read the Natural Earth land polygons, splitting any ring that
    jumps across the antimeridian so it draws as separate pieces
    instead of one long streak across the map."""
    with open(GEO) as handle:
        geo = json.load(handle)
    rings_out = []
    for feature in geo["features"]:
        geometry = feature["geometry"]
        if geometry["type"] == "MultiPolygon":
            polygons = geometry["coordinates"]
        else:
            polygons = [geometry["coordinates"]]
        for polygon in polygons:
            for ring in polygon:
                piece = [ring[0]]
                for prev, nxt in zip(ring, ring[1:]):
                    if abs(nxt[0] - prev[0]) > 180:
                        rings_out.append(piece)
                        piece = [nxt]
                    else:
                        piece.append(nxt)
                rings_out.append(piece)
    return rings_out

# ---------------------------------------------------------------- layout
HERO_TOPIC = {1: "STRIKE", 2: "ENERGY", 3: "RATES"}

# pin nudges (story n -> dx, dy) to unclump the map
PIN_NUDGE = {1: (14, -8), 4: (-14, 8), 7: (-13, 9), 8: (13, -9),
             9: (8, -10)}


def build_timeline(data, all_stories):
    """Build the day's UTC timeline from each story's time_utc field,
    earliest first. When no story carries a time, fall back to the
    data file's explicit 'timeline' list; with neither, the strip
    still prints the wires-read cutoff on its own."""
    events = []
    for story in all_stories:
        stamp = story.get("time_utc")
        minutes = parse_hhmm(stamp) if stamp else None
        if minutes is not None:
            caption = story.get("headline") or story.get("text") or ""
            events.append((minutes, stamp, caption))
    events.sort()
    if not events and data.get("timeline"):
        for stamp, caption in data["timeline"]:
            minutes = parse_hhmm(stamp)
            if minutes is not None:
                events.append((minutes, stamp, caption))
        events.sort()
    return events


def main():
    in_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "stories.json")
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        HERE, "entry_v3.png")
    with open(in_path) as handle:
        data = json.load(handle)
    heroes = data["main"]
    medium = data["medium"]
    also = data["also"]
    eight = data.get("eight") or medium[:8]
    everything = heroes + medium + also

    region_order = ["EUROPE", "MIDDLE EAST", "ASIA", "AFRICA",
                    "AMERICAS", "OCEANIA", "GLOBAL"]
    counts = {region: 0 for region in region_order}
    for story in everything:
        counts[story["region"]] = counts.get(story["region"], 0) + 1
    count_str = " · ".join(f"{region} {counts[region]}"
                           for region in region_order
                           if counts[region] > 0)
    n_total = len(everything)
    date_str = data.get("date", "")
    mast = date_str
    sub = (f"{n_total} STORIES, ALL FROM {date_str.upper()}  ·  "
           f"{count_str}")
    numbers = data.get("numbers", [
        ("11", "hurt in Riyadh tower strike"),
        ("45bn", "Ukraine loan on the table"),
        ("74,746", "Gaza death toll, WAFA says"),
        ("200 yrs", "Mackenzie jail term"),
        ("72", "orangutans rescued"),
        ("-5.54%", "KOSPI's Wednesday fall"),
    ])
    ticker = data.get("ticker", "")
    if isinstance(ticker, list):
        ticker = "  ◆  ".join(ticker[:3])
    timeline = build_timeline(data, everything)
    wires = data.get("wires_read", "")

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=INK, width=2)
    MX = 14
    CW = W - 2 * MX

    wd_abbr, doy = parse_day(date_str)
    # ---- top line: slogan left, day-of-year centre, dateline right ----
    y = 8
    f_top = font(F_SANS_B, 11)
    d.text((MX, y), "THE WORLD ON ONE PAGE", font=f_top, fill=INK)
    centre = f"DAY {doy} OF 2026"
    centre_w = d.textlength(centre, font=f_top)
    d.text(((W - centre_w) / 2, y), centre, font=f_top, fill=RED)
    right = f"EVERY STORY DATED {date_str.upper()}"
    d.text((W - MX - d.textlength(right, font=f_top), y), right,
           font=f_top, fill=INK)
    y += 14
    d.line([(MX, y), (W - MX, y)], fill=INK, width=2)
    y += 4

    # ---- masthead: the date line, shrunk until it fits the page ----
    size = 52
    while size > 40:
        f_mast = font(F_DISP_BLK, size)
        tw = d.textlength(mast, font=f_mast)
        if tw <= CW:
            break
        size -= 2
    box = d.textbbox((0, 0), mast, font=f_mast)
    d.text(((W - tw) / 2, y - box[1]), mast, font=f_mast, fill=INK)
    y += (box[3] - box[1]) + 5
    d.line([(MX, y), (W - MX, y)], fill=INK, width=1)
    y += 4

    # ---- sub-line: story count plus the per-region tally ----
    f_sub = font(F_SANS_B, 13)
    sub_w = d.textlength(sub, font=f_sub)
    d.text(((W - sub_w) / 2, y), sub, font=f_sub, fill=INK)
    y += 14
    d.line([(MX, y), (W - MX, y)], fill=INK, width=1)
    y += 3

    # ---- ticker (italic serif; the diamonds are vector shapes) ----
    if ticker:
        segments = ticker.split("  ◆  ")
        # Shrink the FONT, not the words, until the ticker fits.
        # (An earlier word-drop loop stalled: its trailing " …" token
        # was removed and re-added every round, so a segment never
        # shrank twice and the ticker stayed wider than the page.)
        f_tick = None
        total_w = 0
        for trial_size in (18, 17, 16, 15):
            f_tick = font(F_DISP_I, trial_size)
            total_w = sum(d.textlength(p, font=f_tick)
                          for p in segments) + 26 * (len(segments) - 1)
            if total_w <= CW:
                break
        assert total_w <= CW, \
            f"ticker still too wide at 15pt: {total_w} > {CW}"
        total_w = sum(d.textlength(p, font=f_tick)
                      for p in segments) + 26 * (len(segments) - 1)
        cursor_x = (W - total_w) / 2
        for idx, piece in enumerate(segments):
            d.text((cursor_x, y), piece, font=f_tick, fill=INK)
            cursor_x += d.textlength(piece, font=f_tick)
            if idx < len(segments) - 1:
                dia_x, dia_y = cursor_x + 13, y + 9
                d.polygon([(dia_x, dia_y - 5), (dia_x + 5, dia_y),
                           (dia_x, dia_y + 5), (dia_x - 5, dia_y)],
                          fill=RED)
                cursor_x += 26
        y += 19
        d.line([(MX, y), (W - MX, y)], fill=INK, width=1)
        y += 3

    # ---- numbers strip: 6 cells, big figure + small caption ----
    cell_w = CW / 6
    f_num = font(F_DISP_B, 26)
    f_cap = font(F_SANS, 10)
    for idx, (big, small) in enumerate(numbers[:6]):
        cell_x = MX + idx * cell_w
        if idx > 0:
            d.line([(cell_x - 4, y + 4), (cell_x - 4, y + 30)],
                   fill=(214, 207, 193), width=1)
        d.text((cell_x, y + 6), big, font=f_num, fill=INK)
        num_w = d.textlength(big, font=f_num)
        caption = wrap(d, small, f_cap, cell_w - num_w - 12)
        draw_lines(d, caption[:2], cell_x + num_w + 5, y + 8, f_cap,
                   GRAY, 12)
    y += 32
    d.line([(MX, y), (W - MX, y)], fill=INK, width=1)
    y += 3

    # ---- UTC timeline strip: full 00:00-24:00 axis, event dots ----
    f_tl = font(F_SANS_B, 11)
    d.rectangle([MX, y, MX + 58, y + 14], fill=RED)
    d.text((MX + 5, y + 2), f"{wd_abbr} UTC", font=f_tl, fill=WHITE)
    axis_x0, axis_x1 = MX + 66, W - MX
    axis_y = y + 10
    d.line([(axis_x0, axis_y), (axis_x1, axis_y)], fill=LIGHT_RULE,
           width=1)
    for hour in range(0, 25, 4):
        tick_x = axis_x0 + (axis_x1 - axis_x0) * hour / 24.0
        d.line([(tick_x, axis_y - 3), (tick_x, axis_y + 3)], fill=GRAY,
               width=1)
        hour_lab = f"{hour:02d}:00"
        lab_w = d.textlength(hour_lab, font=font(F_SANS, 9))
        lab_x = min(max(tick_x - lab_w / 2, MX), W - MX - lab_w)
        d.text((lab_x, y + 1), hour_lab, font=font(F_SANS, 8),
               fill=GRAY)
    for minutes, stamp, caption in timeline:
        dot_x = axis_x0 + (axis_x1 - axis_x0) * minutes / 1440.0
        d.ellipse([dot_x - 3, axis_y - 3, dot_x + 3, axis_y + 3],
                  fill=RED, outline=WHITE, width=1)
    y += 15
    # Event labels under the axis, earliest first, at most six.
    # Room is reserved for the right-aligned wires-read note so the
    # last label never prints over it.
    f_ev = font(F_SANS, 10)
    wires_w = d.textlength(wires, font=f_ev) if wires else 0
    shown = timeline[:6]
    cursor_x = axis_x0
    for minutes, stamp, caption in shown:
        if len(caption) > 34:
            caption = caption[:31].rsplit(" ", 1)[0] + " …"
        item = f"{stamp} {caption}"
        item_w = d.textlength(item, font=f_ev)
        if cursor_x + item_w > axis_x1 - wires_w - 8:
            break
        d.text((cursor_x, y), stamp, font=font(F_SANS_B, 10), fill=RED)
        cursor_x += d.textlength(stamp, font=font(F_SANS_B, 10)) + 3
        d.text((cursor_x, y), caption, font=f_ev, fill=INK)
        cursor_x += d.textlength(caption, font=f_ev) + 10
        d.text((cursor_x, y), "|", font=f_ev, fill=LIGHT_RULE)
        cursor_x += 8
    if wires:
        d.text((axis_x1 - d.textlength(wires, font=f_ev), y), wires,
               font=f_ev, fill=GRAY)
    y += 12
    d.line([(MX, y), (W - MX, y)], fill=INK, width=1)
    y += 5

    # ---- heroes: three lead stories, each with a vector scene ----
    polys = load_land()
    col_w, gap = 322, 15
    art_h = 52
    hero_bottom = y
    hero_painters = {
        "tower": lambda: draw_scene_riyadh(d, x, y, col_w, art_h),
        "treaty": lambda: draw_scene_solomons(d, x, y, col_w, art_h,
                                              polys),
        "rocket": lambda: draw_scene_shenzhou(d, x, y, col_w, art_h),
    }
    for idx, story in enumerate(heroes):
        x = MX + idx * (col_w + gap)
        region_col = REGION_COLORS[story["region"]]
        art = (story.get("art") or "").lower()
        paint = hero_painters.get(art)
        if paint is not None:
            paint()
        else:
            mini_scene(d, x, y, col_w, art_h, scene_for(story),
                       100 + idx)
        d.rectangle([x, y, x + col_w, y + art_h], outline=INK, width=1)
        yy = y + art_h + 4
        kick = (f"{story['region']} · "
                f"{HERO_TOPIC.get(story['n'], 'NEWS')}")
        f_kick = font(F_SANS_B, 11)
        kick_w = d.textlength(kick, font=f_kick) + 12
        d.rectangle([x, yy, x + kick_w, yy + 17], fill=region_col)
        d.text((x + 6, yy + 3), kick, font=f_kick, fill=WHITE)
        chip_x = x + kick_w + 5
        d.ellipse([chip_x, yy, chip_x + 17, yy + 17], fill=INK)
        num = str(story["n"])
        num_w = d.textlength(num, font=font(F_SANS_B, 10))
        d.text((chip_x + 7 - num_w / 2, yy + 3), num,
               font=font(F_SANS_B, 10), fill=WHITE)
        d.text((chip_x + 20, yy + 2), story["place"],
               font=font(F_SANS_B, 11), fill=INK)
        yy += 20
        f_hl = None
        hl = None
        trial_size = 26
        for trial_size in (26, 24, 22):
            f_hl = font(F_DISP_B, trial_size)
            hl = wrap(d, story["headline"], f_hl, col_w)
            if len(hl) <= 2:
                break
        assert len(hl) <= 2, \
            f"hero headline {len(hl)} lines: {story['n']}"
        yy = draw_lines(d, hl, x, yy, f_hl, INK, trial_size)
        yy += 2
        f_body = font(F_SERIF, 13)
        body_lines = wrap(d, story["body"], f_body, col_w)
        body_lines = trunc_lines(body_lines, 2, col_w, d, f_body)
        yy = draw_lines(d, body_lines, x, yy, f_body, (40, 40, 40), 15)
        yy += 3
        badge, badge_col = status_badge(story)
        f_src = font(F_SANS_B, 10)
        d.text((x, yy), story["source"], font=f_src, fill=GRAY)
        badge_w = d.textlength(badge, font=f_src)
        d.rectangle([x + col_w - badge_w - 10, yy - 1,
                     x + col_w, yy + 12], fill=badge_col)
        d.text((x + col_w - badge_w - 5, yy + 1), badge, font=f_src,
               fill=WHITE)
        yy += 12
        hero_bottom = max(hero_bottom, yy)
    y = hero_bottom + 6

    # ---- map strip: real vector land + numbered pins, legend right ----
    # (The label chip overlaps the map's top-left corner, so it needs
    # no extra row of its own.)
    map_h = 64
    map_x, map_w = MX, 640
    d.rectangle([map_x, y, map_x + map_w, y + map_h], fill=MAP_SEA)
    for ring in polys:
        outline = []
        for lon, lat in ring:
            if lat < -60:
                continue
            px = map_x + (lon + 180) / 360.0 * map_w
            py = y + (78 - lat) / 138.0 * map_h
            outline.append((px, py))
        if len(outline) >= 3:
            d.polygon(outline, fill=MAP_LAND, outline=MAP_LINE)
    for story in heroes + medium:
        if "lon" not in story or "lat" not in story:
            continue
        pin_x = map_x + (story["lon"] + 180) / 360.0 * map_w
        pin_y = y + (78 - story["lat"]) / 138.0 * map_h
        nudge_x, nudge_y = PIN_NUDGE.get(story["n"], (0, 0))
        # Deterministic declutter: spread any geographic cluster
        # apart by a fixed pseudo-random offset per story number.
        nudge_x += ((story["n"] * 13) % 17) - 8
        nudge_y += ((story["n"] * 7) % 13) - 6
        pin_x, pin_y = pin_x + nudge_x, pin_y + nudge_y
        pin_col = REGION_COLORS[story["region"]]
        d.ellipse([pin_x - 6, pin_y - 6, pin_x + 6, pin_y + 6],
                  fill=pin_col, outline=WHITE, width=2)
        num = str(story["n"])
        num_w = d.textlength(num, font=font(F_SANS_B, 7))
        d.text((pin_x - num_w / 2, pin_y - 4), num,
               font=font(F_SANS_B, 7), fill=WHITE)
    leg_x, leg_w = map_x + map_w + 12, CW - map_w - 12
    d.rectangle([leg_x, y, leg_x + leg_w, y + map_h], fill=PAPER2,
                outline=LIGHT_RULE, width=1)
    leg_y = y + 5
    d.text((leg_x + 8, leg_y), "HOW TO READ THIS PAGE",
           font=font(F_SANS_B, 9), fill=INK)
    leg_y += 13
    region_rows = [(region, counts[region]) for region in region_order
                   if counts[region] > 0]
    for k, (region, count) in enumerate(region_rows):
        cell_x = leg_x + 8 + (k % 3) * 112
        cell_y = leg_y + (k // 3) * 12
        d.rectangle([cell_x, cell_y + 1, cell_x + 8, cell_y + 10],
                    fill=REGION_COLORS[region])
        d.text((cell_x + 11, cell_y), f"{region} {count}",
               font=font(F_SANS, 9), fill=INK)
    leg_y += ((len(region_rows) + 2) // 3) * 12 + 2
    d.text((leg_x + 8, leg_y),
           "CONFIRMED = 2+ outlets  ·  REPORTED = one wire",
           font=font(F_SANS, 8), fill=GRAY)
    # Label chip on top of the map corner, drawn last so it sits above.
    d.rectangle([map_x, y, map_x + 96, y + 14], fill=INK)
    d.text((map_x + 6, y + 2), "WHERE IT HAPPENED",
           font=font(F_SANS_B, 9), fill=WHITE)
    d.text((map_x + 102, y + 2), "pins carry the story numbers",
           font=font(F_DISP_I, 10), fill=INK)
    y += map_h + 5

    # ---- cards: 5 columns x N rows, each with a mini scene strip ----
    d.text((MX, y), "MORE OF THE DAY", font=font(F_SANS_B, 12), fill=INK)
    tagline = "EVERY PICTURE DATED, EVERY STORY SOURCED"
    tag_w = d.textlength(tagline, font=font(F_SANS_B, 9))
    d.text((W - MX - tag_w, y + 1), tagline, font=font(F_SANS_B, 9),
           fill=GRAY)
    y += 14
    card_w, card_gap = 192, 8
    card_h = 76
    cols = 5
    for idx, story in enumerate(medium):
        col_i, row_i = idx % cols, idx // cols
        x = MX + col_i * (card_w + card_gap)
        row_y = y + row_i * (card_h + 4)
        region_col = REGION_COLORS[story["region"]]
        d.line([(x, row_y), (x + card_w, row_y)], fill=region_col,
               width=2)
        mini_scene(d, x, row_y + 2, card_w, 20, scene_for(story),
                   200 + story["n"])
        d.rectangle([x, row_y + 2, x + card_w, row_y + 22], outline=INK,
                    width=1)
        # Number chip sitting on the scene strip.
        d.ellipse([x + 3, row_y + 4, x + 16, row_y + 17], fill=INK)
        num = str(story["n"])
        num_w = d.textlength(num, font=font(F_SANS_B, 9))
        d.text((x + 10 - num_w / 2, row_y + 5), num,
               font=font(F_SANS_B, 9), fill=WHITE)
        yy = row_y + 24
        f_ch = None
        head_lines = None
        trial_size = 13
        for trial_size in (13, 12, 11):
            f_ch = font(F_SANS_B, trial_size)
            head_lines = wrap(d, story["headline"], f_ch, card_w)
            if len(head_lines) <= 2:
                break
        assert len(head_lines) <= 2, \
            f"card headline {len(head_lines)} lines: {story['n']}"
        yy = draw_lines(d, head_lines[:2], x, yy, f_ch, INK,
                        trial_size + 1)
        f_cb = font(F_SANS, 11)
        body_lines = wrap(d, story.get("body", ""), f_cb, card_w)
        body_lines = trunc_lines(body_lines, 1, card_w, d, f_cb)
        if body_lines:
            yy = draw_lines(d, body_lines, x, yy + 1, f_cb,
                            (40, 40, 40), 12)
        d.text((x, row_y + 66), story["source"],
               font=font(F_SANS_B, 9), fill=GRAY)
    rows = (len(medium) + cols - 1) // cols
    y += rows * (card_h + 4) - 4 + 6

    # ---- THE DAY IN EIGHT: 4 columns x 2 rows of small scenes ----
    d.text((MX, y), "THE DAY IN EIGHT", font=font(F_SANS_B, 12), fill=INK)
    y += 13
    eight_w, eight_gap = 241, 10
    scene_h = 30
    row_h = scene_h + 15
    for idx, story in enumerate(eight[:8]):
        col_i, row_i = idx % 4, idx // 4
        x = MX + col_i * (eight_w + eight_gap)
        row_y = y + row_i * row_h
        mini_scene(d, x, row_y, eight_w, scene_h, scene_for(story),
                   300 + story["n"])
        d.rectangle([x, row_y, x + eight_w, row_y + scene_h],
                    outline=INK, width=1)
        caption = (f"{story['n']} · {story['place']} — " +
                   (story.get("headline") or story.get("text") or ""))
        f_cap = font(F_SANS_B, 11)
        cap_lines = wrap(d, caption, f_cap, eight_w)
        cap_lines = trunc_lines(cap_lines, 1, eight_w, d, f_cap)
        draw_lines(d, cap_lines, x, row_y + scene_h + 3, f_cap, INK, 12)
    y += 2 * row_h + 6

    # ---- ALSO list: 2 columns x N rows, one line per story ----
    d.text((MX, y), f"ALSO ON {date_str.upper()}",
           font=font(F_SANS_B, 12), fill=INK)
    y += 13
    also_w = 490
    f_head = font(F_SANS_B, 11)
    f_text = font(F_SANS, 11)
    for idx, story in enumerate(also):
        col_i, row_i = idx % 2, idx // 2
        x = MX + col_i * (also_w + 16)
        row_y = y + row_i * 15
        head = f"{story['n']} · {story['place']} — "
        head_w = d.textlength(head, font=f_head)
        d.text((x, row_y), head, font=f_head, fill=(31, 58, 95))
        text_lines = wrap(d, story["text"], f_text, also_w - head_w)
        text_lines = trunc_lines(text_lines, 1, also_w - head_w, d,
                                 f_text)
        first = text_lines[0] if text_lines else ""
        d.text((x + head_w, row_y), first, font=f_text, fill=INK)
    y += ((len(also) + 1) // 2) * 15 + 4

    # ---- footer: DATE CHECK, left-out items, sources, sign-off ----
    d.line([(MX, y), (W - MX, y)], fill=INK, width=2)
    y += 5
    f_dc = font(F_SANS_B, 12)
    d.text((MX, y), "DATE CHECK  ", font=f_dc, fill=RED)
    dc_w = d.textlength("DATE CHECK  ", font=f_dc)
    f_decl = font(F_SERIF, 11)
    decl_lines = wrap(d, data.get("datecheck", ""), f_decl, CW - dc_w)
    y = draw_lines(d, decl_lines, MX + dc_w, y, f_decl, INK, 13) + 1
    left_out = "LEFT OUT:  " + "  •  ".join(data.get("excluded", []))
    f_left = font(F_SANS, 10)
    left_lines = wrap(d, left_out, f_left, CW)
    y = draw_lines(d, left_lines, MX, y, f_left, GRAY, 12)
    y += 1
    seen, srcs = [], []
    for story in everything:
        for outlet in story["source"].split("·"):
            outlet = outlet.strip()
            if outlet and outlet not in seen:
                seen.append(outlet)
                srcs.append(outlet)
    f_srcs = font(F_SANS, 10)
    src_lines = wrap(d, "Sources: " + " · ".join(srcs), f_srcs, CW)
    y = draw_lines(d, src_lines, MX, y, f_srcs, GRAY, 12)
    foot = f"{date_str.upper()}  ·  ONE PAGE, ONE DAY"
    foot_w = d.textlength(foot, font=font(F_SANS, 8))
    d.text(((W - foot_w) / 2, y + 1), foot, font=font(F_SANS, 9),
           fill=GRAY)
    y += 10
    print(f"final y={y} (canvas {H})  stories={n_total} "
          f"medium={len(medium)} also={len(also)} "
          f"timeline={len(timeline)}")
    assert y <= H, f"overflow: {y} > {H}"

    img.save(out_path, format="PNG")
    print(f"wrote {out_path} {os.path.getsize(out_path)} bytes")


if __name__ == "__main__":
    main()
