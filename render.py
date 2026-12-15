#!/usr/bin/env python3
"""Loaf Achieved — a flour-dusted robot hoists its first sourdough.

Deterministic PIL render (seeded), 1024x1024, written to /output/entry.png
(falls back to ./entry.png). Variant B (peek-over) via LOAF_VARIANT=B.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersample
W = 1024 * S
VARIANT = os.environ.get("LOAF_VARIANT", "A")


def c(v):
    return int(round(v * S))


def layer():
    return Image.new("RGBA", (W, W), (0, 0, 0, 0))


def paste(base, lay, blur=0):
    if blur:
        bbox = lay.getbbox()
        if bbox is None:
            return
        pad = c(blur) * 3 + 4
        box = (max(0, bbox[0]-pad), max(0, bbox[1]-pad),
               min(W, bbox[2]+pad), min(W, bbox[3]+pad))
        crop = lay.crop(box).filter(ImageFilter.GaussianBlur(c(blur)))
        base.alpha_composite(crop, (box[0], box[1]))
        return
    base.alpha_composite(lay)


def vgrad(top, bottom, w=64, h=512):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)],
               fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return im


def radial(inner, outer, size=512):
    im = Image.new("RGB", (size, size), outer)
    d = ImageDraw.Draw(im)
    for r in range(size // 2, 0, -2):
        t = r / (size // 2)
        col = tuple(int(inner[i] + (outer[i] - inner[i]) * t * t) for i in range(3))
        d.ellipse([size / 2 - r, size / 2 - r * 0.92, size / 2 + r, size / 2 + r * 0.92],
                   fill=col)
    return im


def blob_points(cx, cy, rx, ry, wobble, seed, n=48, phase=0.0):
    rng = random.Random(seed)
    ks = [rng.uniform(-wobble, wobble) for _ in range(5)]
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + sum(ks[k] * math.sin((k + 2) * a + phase + k) for k in range(5))
        pts.append((c(cx + rx * r * math.cos(a)), c(cy + ry * r * math.sin(a))))
    return pts


def shaded_blob(base, cx, cy, rx, ry, dark, mid, light, seed, wobble=0.05,
                outline=None, phase=0.0, flat=1.0):
    """Blob with vertical gradient + top-left highlight, clipped to shape."""
    pts = blob_points(cx, cy, rx, ry, wobble, seed, phase=phase)
    if flat < 1.0:
        ymax = c(cy + ry * flat)
        pts = [(x, min(y, ymax)) for x, y in pts]
    x0, y0 = max(0, c(cx-rx*1.25)), max(0, c(cy-ry*1.25))
    x1, y1 = min(W, c(cx+rx*1.25)), min(W, c(cy+ry*1.25))
    lpts = [(x-x0, y-y0) for x, y in pts]
    mask = Image.new("L", (x1-x0, y1-y0), 0)
    ImageDraw.Draw(mask).polygon(lpts, fill=255)
    grad = vgrad(light, dark).resize((x1-x0, y1-y0)).convert("RGBA")
    band = Image.new("RGBA", (x1-x0, y1-y0), (0,0,0,0))
    ImageDraw.Draw(band).ellipse(
        [c(cx-rx*1.15)-x0, c(cy-ry*0.55)-y0, c(cx+rx*1.15)-x0, c(cy+ry*0.75)-y0],
        fill=mid + (150,))
    grad.alpha_composite(band.filter(ImageFilter.GaussianBlur(c(28))))
    hi = Image.new("RGBA", (x1-x0, y1-y0), (0,0,0,0))
    ImageDraw.Draw(hi).ellipse(
        [c(cx-rx*0.78)-x0, c(cy-ry*0.92)-y0, c(cx+rx*0.15)-x0, c(cy-ry*0.05)-y0],
        fill=(255, 246, 225, 165))
    grad.alpha_composite(hi.filter(ImageFilter.GaussianBlur(c(22))))
    grad.putalpha(mask)
    base.alpha_composite(grad, (x0, y0))
    if outline:
        ImageDraw.Draw(base).line(pts + [pts[0]], fill=outline, width=c(5), joint="curve")
    return pts


def rrect(d, box, r, **kw):
    d.rounded_rectangle([c(v) for v in box], radius=c(r), **kw)


def ell(d, box, **kw):
    d.ellipse([c(v) for v in box], **kw)


def flour_puffs(base, cx, cy, spread, count, seed, rmax=16, alpha=200):
    rng = random.Random(seed)
    lay = layer()
    d = ImageDraw.Draw(lay)
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        dist = spread * math.sqrt(rng.random())
        x, y = cx + dist * math.cos(a), cy + dist * 0.72 * math.sin(a)
        r = rng.uniform(3, rmax) * (1.15 - dist / (spread + 1))
        ell(d, [x - r, y - r * 0.8, x + r, y + r * 0.8],
            fill=(255, 253, 247, rng.randint(max(0, alpha - 35), alpha)))
    paste(base, lay, blur=3)


def thick_line(d, pts, width, fill):
    d.line([(c(x), c(y)) for x, y in pts], fill=fill, width=c(width), joint="curve")
    for x, y in (pts[0], pts[-1]):
        ell(d, [x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=fill)


def background(img):
    bg = radial((255, 240, 208), (240, 172, 122)).resize((W, W)).convert("RGBA")
    img.alpha_composite(bg)
    d = ImageDraw.Draw(img)
    # arched window, left, soft morning light
    win = layer()
    wd = ImageDraw.Draw(win)
    wd.pieslice([c(58), c(110), c(268), c(320)], 180, 360, fill=(255, 244, 205, 235))
    wd.rectangle([c(58), c(215), c(268), c(520)], fill=(255, 244, 205, 235))
    wd.arc([c(58), c(110), c(268), c(320)], 180, 360, fill=(176, 106, 70, 255), width=c(10))
    wd.line([(c(58), c(215)), (c(58), c(520))], fill=(176, 106, 70, 255), width=c(10))
    wd.line([(c(268), c(215)), (c(268), c(520))], fill=(176, 106, 70, 255), width=c(10))
    wd.line([(c(58), c(520)), (c(268), c(520))], fill=(176, 106, 70, 255), width=c(10))
    wd.line([(c(163), c(125)), (c(163), c(515))], fill=(176, 106, 70, 255), width=c(8))
    wd.line([(c(63), c(330)), (c(263), c(330))], fill=(176, 106, 70, 255), width=c(8))
    ell(wd, [88, 150, 168, 230], fill=(255, 214, 130, 255))  # sun
    paste(img, win, blur=1)
    glow = layer()
    ell(ImageDraw.Draw(glow), [-80, 40, 430, 620], fill=(255, 226, 160, 90))
    paste(img, glow, blur=40)
    # shelf with jars, right (kept quiet)
    d = ImageDraw.Draw(img)
    rrect(d, [756, 606, 972, 628], 8, fill=(150, 92, 58, 255))
    for x, h, col in [(784, 78, (214, 120, 84)), (838, 102, (240, 205, 150)),
                      (912, 66, (146, 178, 150))]:
        rrect(d, [x, 606 - h, x + 48, 606], 10, fill=col + (255,))
        rrect(d, [x + 4, 598 - h, x + 44, 606 - h + 12], 5, fill=(120, 74, 48, 255))
    # hanging pan silhouette, far right top
    d.line([(c(918), c(0)), (c(918), c(88))], fill=(120, 74, 48, 255), width=c(6))
    ell(d, [866, 86, 970, 190], fill=(96, 110, 118, 255))
    ell(d, [884, 104, 952, 172], fill=(126, 142, 150, 255))
    # counter
    counter = vgrad((196, 128, 80), (140, 84, 50)).resize((W, c(190))).convert("RGBA")
    img.alpha_composite(counter, (0, c(834)))
    d = ImageDraw.Draw(img)
    d.line([(0, c(834)), (W, c(834))], fill=(232, 178, 122, 255), width=c(7))
    for i, y in enumerate((884, 932, 980)):
        d.line([(0, c(y)), (W, c(y + (6 if i % 2 else -4)))],
               fill=(120, 70, 42, 110), width=c(4))
    # rug / floor shadow pool under robot
    sh = layer()
    ell(ImageDraw.Draw(sh), [238, 872, 800, 978], fill=(90, 45, 25, 110))
    paste(img, sh, blur=16)


def flour_bag(img):
    """Tipped-over flour bag at left foot, spilling."""
    lay = layer()
    d = ImageDraw.Draw(lay)
    # spill puddle
    ell(d, [96, 896, 330, 962], fill=(255, 251, 240, 235))
    ell(d, [150, 884, 300, 940], fill=(255, 255, 248, 235))
    # bag body (tilted sack)
    bag = Image.new('RGBA', (c(170), c(210)), (0,0,0,0))
    bd = ImageDraw.Draw(bag)
    rrect(bd, [0, 0, 150, 190], 34, fill=(226, 196, 152, 255))
    rrect(bd, [0, 0, 150, 190], 34, outline=(168, 128, 84, 255), width=c(5))
    rrect(bd, [18, 58, 132, 132], 12, fill=(250, 240, 218, 255))
    ell(bd, [52, 74, 98, 116], fill=(216, 160, 84, 255))  # wheat-ish emblem
    for i in range(3):
        bd.line([(c(75), c(118)), (c(58 + i * 17), c(80))],
                fill=(170, 116, 52, 255), width=c(5))
    rrect(bd, [8, -6, 142, 26], 12, fill=(240, 220, 182, 255))  # folded top
    bag = bag.rotate(38, resample=Image.BICUBIC, expand=True)
    lay.alpha_composite(bag, (c(70), c(672)))
    # flour pouring from mouth
    flour_puffs(lay, 268, 884, 52, 26, seed=7, rmax=13)
    paste(img, lay, blur=0)
    flour_puffs(img, 215, 920, 95, 30, seed=8, rmax=10, alpha=170)


def rolling_pin(img):
    lay = layer()
    d = ImageDraw.Draw(lay)
    thick_line(d, [(742, 922), (922, 884)], 44, (222, 172, 112, 255))
    thick_line(d, [(742, 922), (922, 884)], 44, (222, 172, 112, 255))
    thick_line(d, [(700, 932), (748, 920)], 20, (168, 112, 66, 255))
    thick_line(d, [(916, 886), (964, 876)], 20, (168, 112, 66, 255))
    hl = layer()
    thick_line(ImageDraw.Draw(hl), [(756, 908), (908, 872)], 12, (246, 214, 160, 200))
    lay.alpha_composite(hl.filter(ImageFilter.GaussianBlur(c(5))))
    paste(img, lay)
    flour_puffs(img, 832, 900, 70, 16, seed=9, rmax=9, alpha=150)


def loaf_and_board(img, cx, board_y, tilt, scale=1.0):
    """Board + lopsided sagging loaf, drawn on a layer then tilted."""
    lay = layer()
    d = ImageDraw.Draw(lay)
    bw = 560 * scale
    # board with handle
    rrect(d, [cx - bw / 2, board_y, cx + bw / 2, board_y + 46], 18,
          fill=(186, 130, 78, 255))
    rrect(d, [cx - bw / 2, board_y, cx + bw / 2, board_y + 13], 7,
          fill=(222, 170, 108, 255))
    for i in range(3):
        y = board_y + 10 + i * 9
        d.line([(c(cx - bw / 2 + 18), c(y)), (c(cx + bw / 2 - 18), c(y + 3))],
               fill=(150, 98, 56, 130), width=c(3))
    ell(d, [cx + bw / 2 - 6, board_y + 2, cx + bw / 2 + 44, board_y + 32],
        fill=(186, 130, 78, 255))  # handle nub
    # soft shadow of loaf on board
    sh = layer()
    ell(ImageDraw.Draw(sh), [cx - 235 * scale, board_y - 26, cx + 255 * scale, board_y + 16],
        fill=(90, 50, 22, 120))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(c(10))))
    # loaf: big lopsided dome, heavy right side sagging over the edge
    lx, ly = cx + 18 * scale, board_y - 92 * scale
    shaded_blob(lay, lx, ly, 252 * scale, 118 * scale,
                dark=(146, 82, 34), mid=(205, 138, 66), light=(240, 190, 110),
                seed=21, wobble=0.035, outline=(122, 66, 28, 255), flat=0.86)
    # sagging droop spilling over right edge of board
    shaded_blob(lay, cx + 228 * scale, board_y - 34 * scale, 82 * scale, 72 * scale,
                dark=(140, 78, 32), mid=(198, 130, 60), light=(234, 180, 102),
                seed=22, wobble=0.06)
    d = ImageDraw.Draw(lay)
    # scoring slashes: short diagonal opened cuts
    for sx, sy in [(-158, -46), (-66, -72), (30, -78), (124, -58)]:
        x0, y0 = lx + sx * scale, ly + sy * scale
        pts = [(x0 + 54 * scale * t / 10,
                y0 - 30 * scale * t / 10 + 12 * scale * math.sin(math.pi * t / 10))
               for t in range(11)]
        thick_line(d, pts, 25 * scale, (252, 232, 186, 255))
        thick_line(d, [(x, y + 6 * scale) for x, y in pts], 7 * scale,
                   (214, 164, 96, 200))
    # flour dusting on crust
    flour_puffs(lay, lx - 40 * scale, ly - 66 * scale, 150 * scale, 34,
                seed=23, rmax=15, alpha=185)
    # tilt whole assembly around board centre
    lay = lay.rotate(tilt, resample=Image.BICUBIC, center=(c(cx), c(board_y)))
    img.alpha_composite(lay)
    return lay


HANDS = []


def robot(img, board_y, tilt):
    d = ImageDraw.Draw(img)
    cx = 512
    teal, teal_d, teal_l = (64, 166, 158, 255), (38, 116, 112, 255), (120, 205, 196, 255)
    # legs: braced, left foot slipping forward in flour
    thick_line(d, [(462, 806), (440, 884)], 40, teal_d)
    thick_line(d, [(566, 806), (606, 880)], 40, teal_d)
    # feet (rounded boots)
    rrect(d, [384, 872, 486, 916], 20, fill=(214, 96, 78, 255))
    rrect(d, [384, 872, 486, 892], 10, fill=(238, 138, 112, 255))
    rrect(d, [566, 862, 668, 906], 20, fill=(214, 96, 78, 255))
    rrect(d, [566, 862, 668, 882], 10, fill=(238, 138, 112, 255))
    flour_puffs(img, 435, 900, 60, 18, seed=31, rmax=11, alpha=190)
    # body: round belly
    shaded_blob(img, cx, 722, 168, 140, dark=(36, 112, 108), mid=(64, 166, 158),
                light=(140, 216, 205), seed=32, wobble=0.012,
                outline=(28, 92, 90, 255))
    d = ImageDraw.Draw(img)
    # apron
    apron = layer()
    ad = ImageDraw.Draw(apron)
    ad.polygon([(c(430), c(640)), (c(594), c(640)), (c(636), c(838)), (c(388), c(838))],
               fill=(252, 246, 230, 255))
    rrect(ad, [448, 596, 576, 668], 18, fill=(252, 246, 230, 255))  # bib
    # gingham trim
    for x in range(404, 624, 28):
        ad.line([(c(x), c(806)), (c(x - 12), c(838))], fill=(222, 110, 96, 200), width=c(9))
    ad.line([(c(392), c(806)), (c(632), c(806))], fill=(222, 110, 96, 255), width=c(7))
    rrect(ad, [478, 724, 546, 782], 12, outline=(216, 196, 164, 255), width=c(5))
    # heart on pocket
    ad.polygon([(c(512), c(766)), (c(492), c(742)), (c(502), c(728)), (c(512), c(738)),
                (c(522), c(728)), (c(532), c(742))], fill=(222, 110, 96, 255))
    # apron shading + flour smears
    sh = layer()
    ell(ImageDraw.Draw(sh), [540, 600, 660, 860], fill=(190, 168, 138, 90))
    apron.alpha_composite(sh.filter(ImageFilter.GaussianBlur(c(18))))
    img.alpha_composite(apron)
    flour_puffs(img, 470, 700, 85, 30, seed=33, rmax=15, alpha=205)
    flour_puffs(img, 575, 790, 60, 20, seed=34, rmax=12, alpha=190)
    d = ImageDraw.Draw(img)
    # neck + head
    rrect(d, [486, 566, 538, 616], 12, fill=teal_d)
    # ears / side dials
    ell(d, [300, 452, 362, 528], fill=(238, 166, 84, 255))
    ell(d, [662, 452, 724, 528], fill=(238, 166, 84, 255))
    ell(d, [318, 470, 344, 510], fill=(196, 118, 52, 255))
    ell(d, [680, 470, 706, 510], fill=(196, 118, 52, 255))
    # head shell
    shaded_blob(img, cx, 462, 196, 158, dark=(40, 122, 118), mid=(72, 174, 165),
                light=(150, 222, 211), seed=35, wobble=0.008,
                outline=(28, 92, 90, 255))
    d = ImageDraw.Draw(img)
    # face screen
    face = layer()
    fd = ImageDraw.Draw(face)
    rrect(fd, [362, 372, 662, 566], 86, fill=(30, 52, 58, 255))
    sheen = layer()
    ell(ImageDraw.Draw(sheen), [380, 360, 560, 470], fill=(140, 210, 205, 70))
    face.alpha_composite(sheen.filter(ImageFilter.GaussianBlur(c(16))))
    # clip sheen to face: redraw border ring
    fd = ImageDraw.Draw(face)
    rrect(fd, [362, 372, 662, 566], 86, outline=(24, 84, 82, 255), width=c(7))
    img.alpha_composite(face)
    d = ImageDraw.Draw(img)
    # eyes: left big + hopeful, right squinting with pride (happy crescent)
    glow = layer()
    gd = ImageDraw.Draw(glow)
    ell(gd, [408, 420, 486, 512], fill=(255, 190, 84, 160))
    ell(gd, [548, 446, 626, 500], fill=(255, 190, 84, 140))
    paste(img, glow, blur=12)
    d = ImageDraw.Draw(img)
    ell(d, [424, 430, 470, 500], fill=(255, 205, 102, 255))       # left eye
    ell(d, [434, 440, 456, 468], fill=(255, 248, 222, 255))       # sparkle
    # right eye: squint — thick downward crescent
    d.arc([c(552), c(428), c(622), c(492)], start=15, end=165,
          fill=(255, 205, 102, 255), width=c(17))
    # raised proud brow over squint, soft brow over big eye
    d.arc([c(418), c(398), c(478), c(448)], start=200, end=330,
          fill=(255, 226, 160, 255), width=c(9))
    d.arc([c(548), c(404), c(626), c(452)], start=195, end=340,
          fill=(255, 226, 160, 255), width=c(9))
    # cheeks
    for bx in (392, 592):
        bl = layer()
        ell(ImageDraw.Draw(bl), [bx, 492, bx + 62, 532], fill=(244, 130, 104, 150))
        paste(img, bl, blur=8)
    d = ImageDraw.Draw(img)
    # small open proud smile, slightly lopsided
    d.pieslice([c(478), c(486), c(552), c(556)], start=8, end=168,
               fill=(255, 214, 150, 255))
    d.pieslice([c(490), c(500), c(540), c(548)], start=10, end=166,
               fill=(146, 66, 52, 255))
    ell(d, [500, 524, 532, 544], fill=(238, 130, 116, 255))  # tongue
    # flour dusted over face + head: patches, a handprint-ish smear, dust cap
    flour_puffs(img, 430, 392, 62, 26, seed=36, rmax=16, alpha=215)
    flour_puffs(img, 618, 540, 48, 20, seed=37, rmax=13, alpha=200)
    flour_puffs(img, 512, 322, 130, 30, seed=38, rmax=17, alpha=205)
    flour_puffs(img, 352, 500, 40, 14, seed=39, rmax=11, alpha=180)
    rim = layer()
    ImageDraw.Draw(rim).arc([c(330), c(316), c(694), c(608)], start=-58, end=38,
                            fill=(255, 226, 170, 190), width=c(11))
    paste(img, rim, blur=4)
    # arms hoisting the board (drawn after body, hands grip board underside)
    ang = math.radians(tilt)
    def board_pt(x):
        dx = x - cx
        return (cx + dx * math.cos(ang), board_y - dx * math.sin(ang))
    lx, ly = board_pt(cx - 238)
    rx, ry = board_pt(cx + 238)
    d = ImageDraw.Draw(img)
    for (sx, sy), (hx, hy), bend in [((372, 668), (lx, ly + 26), -46),
                                      ((652, 668), (rx, ry + 26), 52)]:
        mx, my = (sx + hx) / 2 + bend, (sy + hy) / 2
        # upper + forearm with elbow joint
        thick_line(d, [(sx, sy), (mx, my)], 46, teal_d)
        thick_line(d, [(mx, my), (hx, hy)], 40, teal)
        ell(d, [mx - 27, my - 27, mx + 27, my + 27], fill=(238, 166, 84, 255))
        ell(d, [mx - 12, my - 12, mx + 12, my + 12], fill=(196, 118, 52, 255))
        HANDS.append((hx, hy))
    flour_puffs(img, lx, ly + 10, 44, 12, seed=40, rmax=10, alpha=180)
    flour_puffs(img, rx, ry + 10, 44, 12, seed=41, rmax=10, alpha=180)


def render():
    img = Image.new("RGBA", (W, W), (255, 236, 199, 255))
    background(img)
    if VARIANT == "B":
        board_y, tilt, scale = 452, -7, 1.12
    else:
        board_y, tilt, scale = 268, -9, 1.0
    # flour burst halo behind head
    flour_puffs(img, 512, 430, 265, 90, seed=51, rmax=26, alpha=150)
    flour_bag(img)
    rolling_pin(img)
    robot(img, board_y, tilt)
    loaf_and_board(img, 512, board_y, tilt, scale)
    d = ImageDraw.Draw(img)
    for hx, hy in HANDS:
        ell(d, [hx - 40, hy - 16, hx + 40, hy + 38], fill=(250, 240, 222, 255))
        ell(d, [hx - 40, hy - 16, hx + 40, hy + 38],
            outline=(196, 168, 130, 255), width=c(4))
        for i in (-1, 0, 1):
            ell(d, [hx + i * 24 - 12, hy - 34, hx + i * 24 + 12, hy - 2],
                fill=(252, 246, 230, 255))
            ell(d, [hx + i * 24 - 12, hy - 34, hx + i * 24 + 12, hy - 2],
                outline=(196, 168, 130, 255), width=c(3))
    # falling crumbs from the sagging side + drifting flour motes
    rng = random.Random(61)
    d = ImageDraw.Draw(img)
    ang = math.radians(tilt)
    tip_x = 512 + 290 * math.cos(ang)
    tip_y = board_y - 290 * math.sin(ang)
    for i in range(9):
        x = tip_x + rng.uniform(-14, 30)
        y = tip_y + 26 + i * rng.uniform(16, 30)
        r = rng.uniform(4, 9)
        ell(d, [x - r, y - r, x + r, y + r], fill=(196, 130, 64, 235))
    flour_puffs(img, 512, 380, 330, 46, seed=62, rmax=8, alpha=130)
    # warm vignette
    vig = radial((0, 0, 0), (0, 0, 0))
    # build vignette alpha from radial gradient
    v = Image.new("L", (512, 512), 0)
    vd = ImageDraw.Draw(v)
    for r in range(256, 0, -2):
        a = int(42 * max(0.0, (r / 256 - 0.55) / 0.45) ** 2)
        vd.ellipse([256 - r, 256 - r, 256 + r, 256 + r], fill=a)
    # invert: centre transparent
    v = v.point(lambda p: 42 - p if p else 42)
    dark = Image.new("RGBA", (W, W), (80, 38, 20, 255))
    dark.putalpha(v.resize((W, W)).filter(ImageFilter.GaussianBlur(c(30))))
    img.alpha_composite(dark)
    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    return out


def main():
    img = render()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        img.save(path, optimize=True)
    except OSError:
        path = "./entry.png"
        img.save(path, optimize=True)
    print(f"wrote {path} {img.size}")


if __name__ == "__main__":
    main()
