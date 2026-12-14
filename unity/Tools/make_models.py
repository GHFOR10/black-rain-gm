#!/usr/bin/env python3
"""
«باران سیاه» (Black Rain) — procedural models + textures for Unity Android FPS.

Run with system python3 (generates PIL textures, then invokes Blender headless):
    python3 make_models.py
Or inside Blender directly (textures must already exist):
    blender -b --python make_models.py

Outputs:
    ../Assets/Models/{street,zombie,gun}.fbx
    ../Assets/Textures/*.png
    ./preview.png, ./README-models.txt

Coordinate convention
---------------------
Authored in Blender (X right, Y depth, Z up) and exported FBX with
axis_forward='-Z', axis_up='Y' (the standard Unity recipe).
Unity import mapping:  Blender (x, y, z) -> Unity (x, z, -y).
Therefore in Blender the zombie/gun face -Y so that in Unity they face +Z,
the street length runs along Blender Y = Unity Z, and Blender Z = Unity Y (up).
Import in Unity with default settings (Bake Axis Conversion OFF, scale 1).
"""
import os, sys, math, random, subprocess

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
MODELS = os.path.join(ROOT, "Assets", "Models")
TEXTURES = os.path.join(ROOT, "Assets", "Textures")

try:
    import bpy  # noqa
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

# ======================================================================
# PART 1 — procedural textures (PIL + numpy, system python only)
# ======================================================================
def generate_textures():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    os.makedirs(TEXTURES, exist_ok=True)
    rng = random.Random(1403)
    np_rng = np.random.default_rng(1403)

    def save(img, name):
        p = os.path.join(TEXTURES, name + ".png")
        img.convert("RGB").save(p, optimize=True)
        print("texture", name, img.size, os.path.getsize(p))

    def grain(img, amp=14, mono=True):
        a = np.asarray(img).astype(np.int16)
        if mono:
            n = np_rng.integers(-amp, amp + 1, a.shape[:2])[..., None]
            a = a + n
        else:
            a = a + np_rng.integers(-amp, amp + 1, a.shape)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

    def blotches(img, count, colors, rmin=30, rmax=220, alpha=(18, 60)):
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        W, H = img.size
        for _ in range(count):
            r = rng.uniform(rmin, rmax)
            x, y = rng.uniform(-r, W), rng.uniform(-r, H)
            c = rng.choice(colors)
            d.ellipse([x, y, x + r * rng.uniform(0.7, 1.8), y + r],
                      fill=c + (rng.randint(*alpha),))
        ov = ov.filter(ImageFilter.GaussianBlur(18))
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    def speckle(d, W, H, count, colors, smin=1, smax=3):
        for _ in range(count):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            s = rng.uniform(smin, smax)
            d.ellipse([x, y, x + s, y + s], fill=rng.choice(colors))

    def cracks(d, W, H, count, color=(18, 16, 15), width=2):
        for _ in range(count):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            pts = [(x, y)]
            ang = rng.uniform(0, 6.28)
            for _ in range(rng.randint(5, 14)):
                ang += rng.uniform(-0.7, 0.7)
                step = rng.uniform(14, 46)
                x += math.cos(ang) * step; y += math.sin(ang) * step
                pts.append((x, y))
            d.line(pts, fill=color, width=width)

    def streaks(img, count, color=(10, 10, 10), alpha=(25, 80), wmax=26):
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        W, H = img.size
        for _ in range(count):
            x = rng.uniform(0, W); y0 = rng.uniform(0, H * 0.6)
            ln = rng.uniform(H * 0.15, H * 0.7); w = rng.uniform(3, wmax)
            d.rectangle([x, y0, x + w, y0 + ln], fill=color + (rng.randint(*alpha),))
        ov = ov.filter(ImageFilter.GaussianBlur(6))
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    def vignette_dark_bottom(img, strength=70):
        W, H = img.size
        grad = np.linspace(0, strength, H)[:, None, None]
        a = np.asarray(img).astype(np.int16) - grad
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

    # ---- brick (tileable: 248+8 period, 56+8 rows) ----
    def brick(name, palette, mortar, soot=0.0):
        S = 1024
        img = Image.new("RGB", (S, S), mortar)
        d = ImageDraw.Draw(img)
        bh, bw, m = 56, 248, 8
        row = 0
        y = 0
        while y < S:
            off = -128 if row % 2 else 0
            x = off
            while x < S:
                c = list(rng.choice(palette))
                v = rng.randint(-16, 16)
                c = tuple(max(0, min(255, ch + v)) for ch in c)
                d.rectangle([x, y, x + bw, y + bh], fill=c)
                d.rectangle([x, y, x + bw, y + 5],
                            fill=tuple(min(255, ch + 22) for ch in c))
                d.rectangle([x, y + bh - 6, x + bw, y + bh],
                            fill=tuple(max(0, ch - 26) for ch in c))
                for _ in range(26):
                    px, py = x + rng.uniform(4, bw - 4), y + rng.uniform(4, bh - 4)
                    s = rng.uniform(1, 4)
                    d.ellipse([px, py, px + s, py + s],
                              fill=tuple(max(0, ch + rng.randint(-34, 20)) for ch in c))
                if rng.random() < 0.10:  # chipped / burnt brick
                    cx0 = x + rng.uniform(0, bw - 80)
                    d.rectangle([cx0, y + rng.uniform(0, bh - 20),
                                 cx0 + rng.uniform(40, 80), y + bh], fill=(28, 22, 20))
                x += bw + m
            y += bh + m; row += 1
        img = blotches(img, 26, [(20, 16, 14), (60, 48, 38), (12, 12, 14)], 60, 300, (14, 44))
        img = streaks(img, 22, (14, 12, 10), (18, 55))
        if soot:
            img = blotches(img, 40, [(5, 5, 6)], 80, 340, (30, int(30 + soot * 90)))
        d = ImageDraw.Draw(img)
        cracks(d, S, S, 7)
        img = grain(img, 11)
        save(img, name)

    brick("brick", [(122, 62, 48), (108, 52, 40), (134, 74, 54), (96, 48, 42),
                    (116, 66, 50), (88, 44, 38)], (74, 66, 58))
    brick("brick_dark", [(74, 48, 42), (64, 42, 38), (82, 54, 44), (52, 38, 36),
                         (70, 50, 40)], (46, 42, 40), soot=0.8)

    # ---- stone blocks ----
    S = 1024
    img = Image.new("RGB", (S, S), (52, 50, 48))
    d = ImageDraw.Draw(img)
    bh, bw, m = 120, 248, 8
    row, y = 0, 0
    while y < S:
        off = -128 if row % 2 else 0
        x = off
        while x < S:
            base = rng.choice([(104, 100, 92), (94, 92, 88), (112, 106, 96), (86, 84, 82)])
            v = rng.randint(-12, 12)
            c = tuple(ch + v for ch in base)
            d.rectangle([x, y, x + bw, y + bh], fill=c)
            d.rectangle([x, y, x + bw, y + 7], fill=tuple(min(255, ch + 20) for ch in c))
            d.rectangle([x, y + bh - 8, x + bw, y + bh], fill=tuple(max(0, ch - 24) for ch in c))
            speckle(d, 0, 0, 0, [c])  # no-op keeps rng order simple
            for _ in range(70):
                px, py = x + rng.uniform(3, bw - 3), y + rng.uniform(3, bh - 3)
                s = rng.uniform(1, 4)
                d.ellipse([px, py, px + s, py + s],
                          fill=tuple(max(0, ch + rng.randint(-30, 18)) for ch in c))
            x += bw + m
        y += bh + m; row += 1
    img = blotches(img, 30, [(30, 32, 28), (16, 18, 16), (70, 68, 58)], 50, 280, (14, 48))
    img = streaks(img, 26, (18, 20, 16), (16, 50))
    d = ImageDraw.Draw(img); cracks(d, S, S, 9)
    save(grain(img, 10), "stone")

    # ---- wet asphalt (2048) ----
    S = 2048
    img = Image.new("RGB", (S, S), (30, 32, 38))
    img = blotches(img, 90, [(18, 20, 26), (44, 48, 58), (24, 28, 38), (52, 54, 60)],
                   80, 520, (16, 52))
    d = ImageDraw.Draw(img)
    speckle(d, S, S, 26000, [(58, 60, 66), (20, 21, 25), (74, 76, 82), (40, 42, 48)], 1, 3.4)
    # patched tar seams
    for _ in range(9):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        w, h = rng.uniform(200, 700), rng.uniform(120, 420)
        d.rectangle([x, y, x + w, y + h], fill=(22, 23, 28))
        d.rectangle([x, y, x + w, y + h], outline=(12, 12, 14), width=6)
    # wet reflective sheen streaks (bluish)
    img = streaks(img, 60, (86, 104, 128), (10, 34), wmax=60)
    img = blotches(img, 34, [(70, 88, 112), (52, 66, 88)], 60, 300, (12, 36))
    d = ImageDraw.Draw(img)
    cracks(d, S, S, 26, color=(12, 12, 14), width=3)
    speckle(d, S, S, 5000, [(66, 68, 74), (16, 17, 20)], 1, 2.6)
    save(grain(img, 9), "asphalt")

    # ---- sidewalk concrete slabs ----
    S = 1024
    img = Image.new("RGB", (S, S), (88, 88, 90))
    d = ImageDraw.Draw(img)
    for i in range(2):
        for j in range(2):
            base = rng.choice([(96, 96, 98), (88, 88, 92), (102, 100, 98)])
            d.rectangle([i * 512 + 5, j * 512 + 5, (i + 1) * 512 - 5, (j + 1) * 512 - 5],
                        fill=base)
    d.rectangle([0, 0, S, S], outline=(40, 40, 42), width=10)
    d.line([(512, 0), (512, S)], fill=(40, 40, 42), width=10)
    d.line([(0, 512), (S, 512)], fill=(40, 40, 42), width=10)
    speckle(d, S, S, 9000, [(70, 70, 74), (116, 114, 112), (54, 54, 58)], 1, 3)
    img = blotches(img, 36, [(34, 36, 40), (52, 54, 58), (24, 26, 30)], 50, 300, (16, 54))
    img = streaks(img, 14, (30, 34, 40), (14, 40))
    d = ImageDraw.Draw(img); cracks(d, S, S, 12, color=(38, 38, 40))
    save(grain(img, 10), "sidewalk")

    # ---- windows ----
    def window(name, kind):
        W, H = 512, 768
        img = Image.new("RGB", (W, H), (38, 34, 30))  # frame
        d = ImageDraw.Draw(img)
        # frame shading
        d.rectangle([0, 0, W, 26], fill=(66, 60, 52))
        d.rectangle([0, H - 30, W, H], fill=(22, 20, 18))
        d.rectangle([26, 26, W - 26, H - 30], fill=(16, 18, 24))
        gx0, gy0, gx1, gy1 = 40, 40, W - 40, H - 44
        if kind == "lit":
            for yy in range(gy0, gy1):
                t = (yy - gy0) / (gy1 - gy0)
                c = (int(255 - 60 * t), int(176 - 70 * t), int(84 - 46 * t))
                d.line([(gx0, yy), (gx1, yy)], fill=c)
            # curtains
            for side in (0, 1):
                for i in range(9):
                    x = gx0 + i * 13 if side == 0 else gx1 - i * 13
                    d.line([(x, gy0), (x + (26 if side == 0 else -26), gy1)],
                           fill=(150, 84, 44), width=9)
            # silhouette of a person / plant
            if rng.random() < 0.8:
                cx = rng.uniform(W * 0.38, W * 0.62)
                d.ellipse([cx - 34, H * 0.42, cx + 34, H * 0.42 + 78], fill=(44, 26, 18))
                d.rectangle([cx - 52, H * 0.52, cx + 52, gy1], fill=(44, 26, 18))
            d.rectangle([gx0, gy1 - 60, gx1, gy1], fill=(120, 66, 30))  # sill shadow
        elif kind == "fire":
            for yy in range(gy0, gy1):
                t = (yy - gy0) / (gy1 - gy0)
                c = (int(255 - 40 * t), int(120 + 90 * t), int(20 + 30 * t))
                d.line([(gx0, yy), (gx1, yy)], fill=c)
            for _ in range(46):  # flame tongues
                x = rng.uniform(gx0, gx1); base = gy1
                h = rng.uniform(180, 560); w = rng.uniform(26, 80)
                col = rng.choice([(255, 210, 90), (255, 150, 40), (255, 90, 16), (200, 44, 8)])
                d.polygon([(x - w / 2, base), (x + w / 2, base),
                           (x + rng.uniform(-30, 30), base - h)], fill=col)
            for _ in range(30):  # smoke / char
                x, y = rng.uniform(gx0, gx1), rng.uniform(gy0, gy0 + 220)
                r = rng.uniform(30, 110)
                d.ellipse([x - r, y - r / 2, x + r, y + r / 2], fill=(26, 16, 12))
            img = img.filter(ImageFilter.GaussianBlur(2))
            d = ImageDraw.Draw(img)
        else:  # dark
            for yy in range(gy0, gy1):
                t = (yy - gy0) / (gy1 - gy0)
                c = (int(26 - 12 * t), int(34 - 16 * t), int(48 - 24 * t))
                d.line([(gx0, yy), (gx1, yy)], fill=c)
            # faint diagonal reflection + rain streaks
            d.polygon([(gx0 + 60, gy1), (gx0 + 210, gy0), (gx0 + 300, gy0), (gx0 + 150, gy1)],
                      fill=(52, 66, 84))
            for _ in range(40):
                x = rng.uniform(gx0, gx1); y = rng.uniform(gy0, gy1 - 120)
                d.line([(x, y), (x - 4, y + rng.uniform(40, 130))], fill=(70, 86, 104), width=2)
            if rng.random() < 0.7:  # cracked pane
                cx, cy = rng.uniform(W * .3, W * .7), rng.uniform(H * .3, H * .6)
                for _ in range(9):
                    a = rng.uniform(0, 6.28); ln = rng.uniform(50, 170)
                    d.line([(cx, cy), (cx + math.cos(a) * ln, cy + math.sin(a) * ln)],
                           fill=(120, 134, 150), width=2)
        # mullions
        d.rectangle([W // 2 - 11, gy0, W // 2 + 11, gy1], fill=(34, 30, 26))
        d.rectangle([gx0, H // 2 - 11, gx1, H // 2 + 11], fill=(34, 30, 26))
        d.rectangle([gx0, gy0, gx1, gy1], outline=(20, 18, 16), width=8)
        img = img.resize((1024, 1024), Image.LANCZOS)
        save(grain(img, 6), name)

    window("window_lit", "lit")
    window("window_dark", "dark")
    window("window_fire", "fire")

    # ---- wood planks ----
    S = 1024
    img = Image.new("RGB", (S, S), (96, 66, 40))
    d = ImageDraw.Draw(img)
    ph = 128
    for row in range(S // ph):
        base = rng.choice([(110, 76, 46), (96, 64, 38), (122, 86, 52), (84, 56, 34)])
        d.rectangle([0, row * ph, S, (row + 1) * ph], fill=base)
        for _ in range(46):  # grain lines
            y = row * ph + rng.uniform(4, ph - 4)
            pts = [(x, y + math.sin(x / rng.uniform(60, 160)) * rng.uniform(1, 4))
                   for x in range(0, S + 1, 64)]
            d.line(pts, fill=tuple(max(0, ch - rng.randint(18, 44)) for ch in base), width=2)
        for _ in range(2):  # knots
            x, y = rng.uniform(40, S - 40), row * ph + rng.uniform(24, ph - 24)
            for r in (16, 11, 6):
                d.ellipse([x - r, y - r * .7, x + r, y + r * .7],
                          outline=tuple(max(0, ch - 40) for ch in base), width=3)
        d.line([(0, row * ph), (S, row * ph)], fill=(40, 26, 16), width=6)
        for nx in (36, S - 36):  # nails
            d.ellipse([nx - 6, row * ph + ph // 2 - 6, nx + 6, row * ph + ph // 2 + 6],
                      fill=(52, 52, 56))
    img = blotches(img, 24, [(40, 28, 18), (24, 20, 16)], 50, 260, (14, 46))
    save(grain(img, 9), "wood")

    # ---- rusty metal panels ----
    S = 1024
    img = Image.new("RGB", (S, S), (86, 74, 66))
    img = blotches(img, 70, [(150, 84, 44), (120, 62, 34), (96, 58, 40), (64, 56, 52),
                             (170, 102, 54)], 30, 300, (30, 90))
    d = ImageDraw.Draw(img)
    speckle(d, S, S, 14000, [(176, 108, 58), (70, 44, 30), (110, 96, 86), (48, 40, 36)], 1, 4)
    for x in (0, 341, 682):  # panel seams + rivets
        d.line([(x, 0), (x, S)], fill=(36, 30, 28), width=6)
        for y in range(40, S, 92):
            d.ellipse([x + 16, y, x + 34, y + 18], fill=(58, 50, 46))
            d.ellipse([x + 19, y + 3, x + 28, y + 10], fill=(140, 128, 116))
    img = streaks(img, 34, (120, 62, 30), (20, 70))
    d = ImageDraw.Draw(img); cracks(d, S, S, 5, color=(40, 30, 24))
    save(grain(img, 12), "rust_metal")

    # ---- car body (desaturated so material tint can recolor) ----
    S = 1024
    img = Image.new("RGB", (S, S), (150, 152, 156))
    img = blotches(img, 40, [(128, 130, 136), (166, 168, 172), (110, 112, 118)], 80, 380, (18, 50))
    img = blotches(img, 44, [(150, 88, 50), (116, 66, 38), (70, 58, 50)], 24, 220, (22, 80))
    d = ImageDraw.Draw(img)
    speckle(d, S, S, 7000, [(96, 98, 104), (182, 184, 188), (130, 80, 48)], 1, 3)
    for _ in range(60):  # scratches
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        a = rng.uniform(0, 6.28); ln = rng.uniform(30, 220)
        d.line([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)],
               fill=rng.choice([(196, 198, 202), (84, 84, 90)]), width=2)
    d.line([(0, S * 0.32), (S, S * 0.32)], fill=(70, 72, 78), width=5)  # panel crease
    img = streaks(img, 26, (96, 60, 36), (16, 56))
    img = vignette_dark_bottom(img, 90)
    save(grain(img, 8), "car_body")

    # ---- zombie skin ----
    S = 1024
    img = Image.new("RGB", (S, S), (128, 140, 104))
    img = blotches(img, 80, [(104, 120, 84), (150, 158, 118), (88, 104, 76),
                             (140, 132, 96), (76, 92, 70)], 40, 320, (24, 70))
    d = ImageDraw.Draw(img)
    speckle(d, S, S, 9000, [(92, 108, 74), (162, 170, 132), (70, 84, 60)], 1, 3.4)
    for _ in range(26):  # veins
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        pts = [(x, y)]; a = rng.uniform(0, 6.28)
        for _ in range(10):
            a += rng.uniform(-.6, .6); x += math.cos(a) * 34; y += math.sin(a) * 34
            pts.append((x, y))
        d.line(pts, fill=(74, 88, 84), width=3)
    for _ in range(9):  # wounds / sores
        x, y = rng.uniform(60, S - 60), rng.uniform(60, S - 60)
        r = rng.uniform(22, 70)
        d.ellipse([x - r, y - r * .75, x + r, y + r * .75], fill=(96, 30, 26))
        d.ellipse([x - r * .55, y - r * .4, x + r * .55, y + r * .4], fill=(128, 22, 20))
        d.line([(x, y + r * .5), (x + rng.uniform(-14, 14), y + r * rng.uniform(1.6, 2.8))],
               fill=(110, 18, 18), width=9)
    img = blotches(img, 26, [(40, 44, 34), (24, 28, 22)], 40, 240, (18, 56))
    save(grain(img, 10), "zombie_skin")

    # ---- zombie cloth (torn shirt / trousers) ----
    S = 1024
    img = Image.new("RGB", (S, S), (58, 56, 66))
    d = ImageDraw.Draw(img)
    for x in range(0, S, 6):  # weave
        d.line([(x, 0), (x, S)], fill=(50, 48, 58), width=2)
    for y in range(0, S, 6):
        d.line([(0, y), (S, y)], fill=(64, 62, 72), width=1)
    img = blotches(img, 50, [(38, 36, 44), (76, 72, 80), (30, 32, 30)], 50, 320, (20, 64))
    d = ImageDraw.Draw(img)
    for _ in range(12):  # tears showing dark flesh beneath
        x, y = rng.uniform(40, S - 40), rng.uniform(40, S - 40)
        pts = [(x + rng.uniform(-70, 70), y + rng.uniform(-26, 26)) for _ in range(7)]
        d.polygon(pts, fill=(66, 40, 34))
        d.line(pts + [pts[0]], fill=(88, 84, 92), width=3)
    for _ in range(10):  # blood
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        r = rng.uniform(26, 120)
        d.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=(84, 14, 14))
        d.line([(x, y), (x + rng.uniform(-20, 20), y + r * 2.2)], fill=(76, 12, 12), width=11)
    speckle(d, S, S, 6000, [(34, 32, 40), (92, 88, 98)], 1, 3)
    img = vignette_dark_bottom(img, 60)
    save(grain(img, 9), "zombie_cloth")

    # ---- gun metal ----
    S = 1024
    img = Image.new("RGB", (S, S), (44, 46, 52))
    img = blotches(img, 46, [(34, 36, 42), (58, 60, 68), (28, 30, 36)], 60, 340, (18, 54))
    d = ImageDraw.Draw(img)
    speckle(d, S, S, 9000, [(66, 68, 76), (26, 28, 34), (84, 86, 94)], 1, 2.6)
    for _ in range(90):  # scratches / wear edges
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        a = rng.choice([0, 1.57]) + rng.uniform(-.2, .2); ln = rng.uniform(24, 260)
        d.line([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)],
               fill=rng.choice([(112, 116, 126), (22, 24, 30)]), width=2)
    for _ in range(8):  # faint rust / oil
        x, y = rng.uniform(0, S), rng.uniform(0, S); r = rng.uniform(30, 130)
        d.ellipse([x - r, y - r / 2, x + r, y + r / 2], fill=(66, 48, 34))
    save(grain(img, 8), "gun_metal")

    # ---- roof shingles ----
    S = 1024
    img = Image.new("RGB", (S, S), (40, 38, 44))
    d = ImageDraw.Draw(img)
    rh, rw = 92, 128
    row, y = 0, 0
    while y < S:
        off = -64 if row % 2 else 0
        x = off
        while x < S:
            base = rng.choice([(52, 50, 58), (44, 42, 50), (60, 56, 62), (38, 38, 44)])
            d.rectangle([x + 3, y, x + rw - 3, y + rh], fill=base)
            d.rectangle([x + 3, y + rh - 14, x + rw - 3, y + rh],
                        fill=tuple(max(0, ch - 18) for ch in base))
            x += rw
        y += rh - 22; row += 1
    speckle(d, S, S, 12000, [(70, 68, 76), (26, 26, 32)], 1, 3)
    img = blotches(img, 30, [(20, 22, 26), (54, 58, 52)], 60, 320, (16, 52))
    save(grain(img, 10), "roof")

    # ---- awning stripes (desaturated-ish red/teal via tint) ----
    S = 1024
    img = Image.new("RGB", (S, S), (196, 188, 172))
    d = ImageDraw.Draw(img)
    for i in range(8):
        if i % 2 == 0:
            d.rectangle([i * 128, 0, (i + 1) * 128, S], fill=(150, 52, 44))
    for x in range(0, S, 5):
        d.line([(x, 0), (x, S)], fill=(0, 0, 0), width=1)
    img = blotches(img, 34, [(60, 48, 40), (30, 28, 26), (120, 104, 84)], 50, 300, (16, 58))
    img = streaks(img, 30, (40, 34, 30), (16, 54))
    d = ImageDraw.Draw(img)
    for _ in range(7):  # burn holes
        x, y = rng.uniform(40, S - 40), rng.uniform(40, S - 40); r = rng.uniform(16, 54)
        d.ellipse([x - r, y - r * .7, x + r, y + r * .7], fill=(16, 12, 10))
    save(grain(img, 9), "awning")

    # ---- Persian shop signs (RAQM shaping via PIL) ----
    def sign(name, text, sub, bg, fg, glow):
        W, H = 1024, 512
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)
        d.rectangle([14, 14, W - 14, H - 14], outline=glow, width=8)
        d.rectangle([30, 30, W - 30, H - 30], outline=fg, width=3)
        font_path = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
        size = 190
        while size > 60:
            f = ImageFont.truetype(font_path, size)
            bb = d.textbbox((0, 0), text, font=f, direction="rtl", language="fa")
            if bb[2] - bb[0] < W - 150:
                break
            size -= 12
        # neon glow: draw blurred copies under the sharp text
        for blur, col in ((16, glow), (7, glow)):
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            ld.text((W // 2, H // 2 - 44), text, font=f, fill=col + (255,),
                    anchor="mm", direction="rtl", language="fa")
            img = Image.alpha_composite(
                img.convert("RGBA"),
                layer.filter(ImageFilter.GaussianBlur(blur))).convert("RGB")
        d = ImageDraw.Draw(img)
        d.text((W // 2, H // 2 - 44), text, font=f, fill=fg,
               anchor="mm", direction="rtl", language="fa")
        f2 = ImageFont.truetype(font_path, 64)
        d.text((W // 2, H - 104), sub, font=f2, fill=glow,
               anchor="mm", direction="rtl", language="fa")
        # flicker-dead segment + grime
        img = blotches(img, 16, [(8, 8, 10)], 40, 220, (16, 52))
        img = streaks(img, 12, (6, 6, 8), (14, 44))
        save(grain(img, 7), name)

    sign("sign_cafe", "کافه باران", "قهوه و چای داغ", (18, 14, 22), (255, 214, 150), (255, 120, 40))
    sign("sign_hotel", "هتل ستاره", "اتاق خالی داریم", (12, 16, 30), (190, 224, 255), (50, 150, 255))
    sign("sign_bakery", "نانوایی", "نان تازه هر روز", (26, 18, 10), (255, 226, 170), (255, 170, 60))

    print("TEXTURES DONE")

if not IN_BLENDER:
    if __name__ == "__main__":
        generate_textures()
        blender = os.environ.get(
            "BLENDER",
            os.path.join(os.path.dirname(ROOT), ".tools",
                         "blender-4.2.9-linux-x64", "blender"))
        if not os.path.exists(blender):
            blender = "blender"
        cmd = [blender, "-b", "--python", os.path.abspath(__file__), "--", "--build"]
        print("RUN", " ".join(cmd))
        sys.exit(subprocess.call(cmd))

# ======================================================================
# PART 2 — Blender model building
# ======================================================================
if IN_BLENDER:
    import bpy
    from mathutils import Vector, Matrix
    random.seed(1403)
    os.makedirs(MODELS, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0

    MATS = {}
    def mat(name, tex=None, color=(0.5, 0.5, 0.5), rough=0.9, metallic=0.0,
            emission=None, estr=0.0):
        if name in MATS:
            return MATS[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
        if emission:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1)
            bsdf.inputs["Emission Strength"].default_value = estr
        if tex:
            path = os.path.join(TEXTURES, tex + ".png")
            if os.path.exists(path):
                img = bpy.data.images.load(path)
                node = m.node_tree.nodes.new("ShaderNodeTexImage")
                node.image = img
                node.extension = 'REPEAT'
                # texture * tint
                mix = m.node_tree.nodes.new("ShaderNodeMixRGB")
                mix.blend_type = 'MULTIPLY'
                mix.inputs[0].default_value = 1.0
                mix.inputs[2].default_value = (*color, 1)
                m.node_tree.links.new(node.outputs["Color"], mix.inputs[1])
                m.node_tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
                if emission:  # emissive windows/signs glow with their texture
                    m.node_tree.links.new(node.outputs["Color"],
                                          bsdf.inputs["Emission Color"])
            else:
                print("MISSING TEXTURE", path)
        MATS[name] = m
        return m

    # materials (PascalCase = texture base name)
    M = {}
    M['Brick']       = mat("Brick", "brick", (0.85, 0.78, 0.74), 0.95)
    M['BrickDark']   = mat("BrickDark", "brick_dark", (0.8, 0.76, 0.74), 0.97)
    M['Stone']       = mat("Stone", "stone", (0.82, 0.82, 0.84), 0.92)
    M['Asphalt']     = mat("Asphalt", "asphalt", (0.9, 0.92, 1.0), 0.32, 0.08)
    M['Sidewalk']    = mat("Sidewalk", "sidewalk", (0.8, 0.82, 0.88), 0.55)
    M['WindowLit']   = mat("WindowLit", "window_lit", (1, 1, 1), 0.4,
                           emission=(1.0, 0.55, 0.18), estr=1.6)
    M['WindowDark']  = mat("WindowDark", "window_dark", (1, 1, 1), 0.22, 0.25)
    M['WindowFire']  = mat("WindowFire", "window_fire", (1, 1, 1), 0.5,
                           emission=(1.0, 0.38, 0.06), estr=3.2)
    M['Wood']        = mat("Wood", "wood", (0.85, 0.8, 0.74), 0.92)
    M['RustMetal']   = mat("RustMetal", "rust_metal", (0.9, 0.86, 0.82), 0.68, 0.45)
    M['CarBody']     = mat("CarBody", "car_body", (0.55, 0.10, 0.09), 0.42, 0.55)
    M['CarBodyBlue'] = mat("CarBodyBlue", "car_body", (0.10, 0.20, 0.48), 0.42, 0.55)
    M['CarBodyGrey'] = mat("CarBodyGrey", "car_body", (0.34, 0.35, 0.37), 0.5, 0.5)
    M['ZombieSkin']  = mat("ZombieSkin", "zombie_skin", (0.95, 0.98, 0.92), 0.94)
    M['ZombieCloth'] = mat("ZombieCloth", "zombie_cloth", (1, 1, 1), 0.96)
    M['ZombieClothRed'] = mat("ZombieClothRed", "zombie_cloth", (0.9, 0.35, 0.32), 0.96)
    M['GunMetal']    = mat("GunMetal", "gun_metal", (1, 1, 1), 0.38, 0.85)
    M['GunGrip']     = mat("GunGrip", "wood", (0.42, 0.30, 0.22), 0.85)
    M['Roof']        = mat("Roof", "roof", (0.9, 0.9, 0.96), 0.95)
    M['Awning']      = mat("Awning", "awning", (1, 1, 1), 0.9)
    M['AwningTeal']  = mat("AwningTeal", "awning", (0.25, 0.75, 0.72), 0.9)
    M['SignCafe']    = mat("SignCafe", "sign_cafe", (1, 1, 1), 0.5,
                           emission=(1.0, 0.6, 0.3), estr=1.8)
    M['SignHotel']   = mat("SignHotel", "sign_hotel", (1, 1, 1), 0.5,
                           emission=(0.4, 0.65, 1.0), estr=1.8)
    M['SignBakery']  = mat("SignBakery", "sign_bakery", (1, 1, 1), 0.5,
                           emission=(1.0, 0.68, 0.3), estr=1.8)
    M['EyeGlow']     = mat("EyeGlow", None, (1, 0.05, 0.02), 0.3,
                           emission=(1.0, 0.04, 0.01), estr=7.0)
    M['LampGlow']    = mat("LampGlow", None, (1.0, 0.66, 0.3), 0.3,
                           emission=(1.0, 0.58, 0.2), estr=6.0)
    M['FireGlow']    = mat("FireGlow", None, (1.0, 0.36, 0.05), 0.6,
                           emission=(1.0, 0.32, 0.03), estr=5.0)
    M['SightGlow']   = mat("SightGlow", None, (1, 0.1, 0.05), 0.3,
                           emission=(1.0, 0.08, 0.03), estr=5.0)
    M['Puddle']      = mat("Puddle", None, (0.10, 0.15, 0.22), 0.05, 0.65)
    M['Tire']        = mat("Tire", None, (0.02, 0.02, 0.02), 0.95)
    M['Trim']        = mat("Trim", "stone", (0.62, 0.60, 0.56), 0.9)
    M['Charred']     = mat("Charred", "brick_dark", (0.16, 0.15, 0.15), 1.0)
    M['MetalDark']   = mat("MetalDark", "rust_metal", (0.22, 0.23, 0.26), 0.5, 0.75)
    M['Blood']       = mat("Blood", None, (0.32, 0.015, 0.015), 0.45)
    M['Hair']        = mat("Hair", None, (0.035, 0.03, 0.025), 1.0)
    M['Teeth']       = mat("Teeth", None, (0.72, 0.66, 0.5), 0.6)
    M['HandSkin']    = mat("HandSkin", "zombie_skin", (1.25, 0.82, 0.66), 0.8)
    M['RoadLine']    = mat("RoadLine", None, (0.55, 0.46, 0.18), 0.7)
    M['ConeOrange']  = mat("ConeOrange", None, (0.85, 0.32, 0.05), 0.8)
    M['Sandbag']     = mat("Sandbag", "zombie_cloth", (0.72, 0.64, 0.46), 1.0)

    # ---------- geometry helpers ----------
    def finish(o, material, smooth=False):
        if material:
            o.data.materials.append(material)
        if smooth:
            for p in o.data.polygons:
                p.use_smooth = True
        return o

    def world_uv(o, scale):
        """Planar world-space UVs per face (axis-aligned boxes) so textures tile."""
        me = o.data
        uv = me.uv_layers.active or me.uv_layers.new(name="UVMap")
        # manual matrix (no depsgraph update: much faster in a big scene)
        mw = (Matrix.Translation(o.location) @
              o.rotation_euler.to_matrix().to_4x4())
        for poly in me.polygons:
            n = (mw.to_3x3() @ poly.normal).normalized()
            ax = max(range(3), key=lambda i: abs(n[i]))
            others = [i for i in range(3) if i != ax]
            for li in poly.loop_indices:
                v = mw @ me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (v[others[0]] * scale, v[others[1]] * scale)

    def box(name, loc, dims, material, rot=(0, 0, 0), bevel=0.0,
            uv_mode='face', uv_scale=0.5):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
        o = bpy.context.active_object
        o.name = name
        o.dimensions = dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if bevel:
            mod = o.modifiers.new("bev", 'BEVEL')
            mod.width = bevel; mod.segments = 2
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if uv_mode == 'world':
            world_uv(o, uv_scale)
        return finish(o, material)

    def cyl(name, loc, radius, depth, material, rot=(0, 0, 0), verts=12):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius,
                                            depth=depth, location=loc, rotation=rot)
        o = bpy.context.active_object; o.name = name
        return finish(o, material, smooth=True)

    def cyl_between(name, p1, p2, radius, material, verts=10):
        a, b = Vector(p1), Vector(p2)
        d = b - a
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius,
                                            depth=d.length, location=(a + b) / 2)
        o = bpy.context.active_object; o.name = name
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
        return finish(o, material, smooth=True)

    def sphere(name, loc, radius, material, scale=(1, 1, 1), seg=14, rings=10):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings,
                                             radius=radius, location=loc)
        o = bpy.context.active_object; o.name = name
        o.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return finish(o, material, smooth=True)

    def cone(name, loc, r1, r2, depth, material, rot=(0, 0, 0), verts=12):
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2,
                                        depth=depth, location=loc, rotation=rot)
        o = bpy.context.active_object; o.name = name
        return finish(o, material, smooth=True)

    def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                         major_segments=16, minor_segments=6,
                                         location=loc, rotation=rot)
        o = bpy.context.active_object; o.name = name
        return finish(o, material, smooth=True)

    def plane_facing(name, loc, w, h, material, normal):
        """Single quad, texture upright, facing `normal` (horizontal)."""
        bpy.ops.mesh.primitive_plane_add(location=loc)
        o = bpy.context.active_object; o.name = name
        o.dimensions = (w, h, 0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        n = Vector(normal).normalized()
        up = Vector((0, 0, 1))
        x_axis = up.cross(n)
        basis = Matrix((x_axis, up, n)).transposed().to_4x4()
        o.matrix_world = Matrix.Translation(Vector(loc)) @ basis
        return finish(o, material)

    def empty(name, loc):
        o = bpy.data.objects.new(name, None)
        o.location = loc
        o.empty_display_type = 'PLAIN_AXES'
        o.empty_display_size = 0.4
        scene.collection.objects.link(o)
        return o

    def join_objects(objs, name, origin=(0, 0, 0)):
        objs = [o for o in objs if o and o.type == 'MESH']
        if not objs:
            return None
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        o = bpy.context.active_object
        o.name = name
        scene.cursor.location = origin
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        # joined object inherits the active part's rotation/scale; bake it
        # so Unity gets clean identity transforms (vital for joint rotation)
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        return o

    def tris_of(objs):
        total = 0
        for o in objs:
            if o.type != 'MESH':
                continue
            total += sum(len(p.vertices) - 2 for p in o.data.polygons)
        return total

    def bbox_of(objs):
        pts = []
        bpy.context.view_layer.update()
        for o in objs:
            if o.type == 'MESH':
                pts += [o.matrix_world @ v.co for v in o.data.vertices]
            else:
                pts.append(Vector(o.location))
        mn = Vector((min(p[i] for p in pts) for i in range(3)))
        mx = Vector((max(p[i] for p in pts) for i in range(3)))
        return mn, mx

    # ==================================================================
    # STREET — Blender: length Y -45..45, width X -8..8, ground Z=0.
    # Unity after import: length Z, width X, up Y.  Far end = Blender -Y
    # = Unity +Z.  Building fronts at |x| = 5.3.
    # ==================================================================
    street = []          # mesh objects (joined by material later)
    street_empties = []
    def S(o):
        street.append(o); return o

    FRONT = 5.3
    # road / sidewalks / curbs
    S(box("Road", (0, 0, -0.05), (7.6, 90, 0.1), M['Asphalt'],
          uv_mode='world', uv_scale=0.22))
    for side in (-1, 1):
        S(box("Sidewalk", (side * 4.55, 0, 0.055), (1.5, 90, 0.19), M['Sidewalk'],
              uv_mode='world', uv_scale=0.34))
        S(box("Curb", (side * 3.83, 0, 0.045), (0.14, 90, 0.17), M['Trim'],
              uv_mode='world', uv_scale=0.5))
    # worn centre dashes + crosswalk near far end
    for i in range(-8, 9):
        if i % 3 == 0:
            continue  # missing/worn dashes
        S(box("Dash", (0, i * 5.0, 0.012), (0.17, 2.1, 0.02), M['RoadLine']))
    for i in range(6):
        S(box("Crosswalk", (-3.0 + i * 1.2, -36, 0.012), (0.62, 2.6, 0.02),
              M['Trim']))
    # puddles (glossy discs) + manholes + drains
    for _ in range(26):
        r = random.uniform(0.45, 1.5)
        S(cyl("Puddle", (random.uniform(-3.4, 3.4), random.uniform(-43, 43), 0.014),
              r, 0.018, M['Puddle'], verts=16))
    for my in (-30, -8, 14, 34):
        S(cyl("Manhole", (random.uniform(-2, 2), my, 0.016), 0.42, 0.02,
              M['MetalDark'], verts=18))
    for side in (-1, 1):
        for dy in range(-40, 44, 13):
            S(box("Drain", (side * 3.55, dy, 0.014), (0.4, 0.9, 0.02), M['MetalDark']))

    signs = [M['SignCafe'], M['SignHotel'], M['SignBakery']]
    sign_i = 0
    fire_spots = []
    for side in (-1, 1):
        y = -45.0
        while y < 44.0:
            w = min(random.uniform(7.5, 11.5), 45.0 - y)
            if w < 4:
                break
            h = random.uniform(10, 22)
            depth = 8.0 - FRONT
            cx = side * (FRONT + depth / 2)
            cy = y + w / 2
            burnt = random.random() < 0.22
            bm = M['BrickDark'] if burnt else random.choice(
                [M['Brick'], M['Brick'], M['Stone'], M['BrickDark']])
            S(box("Building", (cx, cy, h / 2), (depth, w, h), bm,
                  uv_mode='world', uv_scale=0.5))
            # plinth + floor bands + cornice + parapet + roof
            S(box("Plinth", (side * (FRONT - 0.04), cy, 0.45), (0.14, w, 0.9),
                  M['Stone'], uv_mode='world', uv_scale=0.5))
            floors = int(h // 3.0)
            for f in range(1, floors):
                S(box("FloorBand", (side * (FRONT - 0.035), cy, f * 3.0),
                      (0.1, w, 0.16), M['Trim'], uv_mode='world', uv_scale=0.5))
            S(box("Cornice", (side * (FRONT - 0.12), cy, h - 0.32), (0.34, w + 0.1, 0.34),
                  M['Trim'], uv_mode='world', uv_scale=0.5))
            S(box("RoofSlab", (cx, cy, h + 0.06), (depth + 0.15, w + 0.15, 0.14),
                  M['Charred'] if burnt else M['Roof'],
                  uv_mode='world', uv_scale=0.3))
            S(box("Parapet", (side * (FRONT + 0.08), cy, h + 0.32), (0.2, w, 0.5),
                  bm, uv_mode='world', uv_scale=0.5))
            # roof props: water tank / AC / chimney / antenna
            roll = random.random()
            if roll < 0.4:
                S(cyl("WaterTank", (cx, cy + random.uniform(-w/4, w/4), h + 0.95),
                      0.85, 1.7, M['RustMetal'], verts=14))
                S(cone("TankRoof", (cx, cy, h + 2.05), 0.95, 0.1, 0.55, M['Roof'], verts=14))
            elif roll < 0.7:
                S(box("RoofAC", (cx, cy, h + 0.45), (1.1, 1.4, 0.8), M['RustMetal'],
                      bevel=0.03))
            if random.random() < 0.6:
                ax_, ay_ = cx + random.uniform(-0.7, 0.7), cy + random.uniform(-w/3, w/3)
                S(cyl("Antenna", (ax_, ay_, h + 1.4), 0.025, 2.8, M['MetalDark'], verts=6))
                for k in range(3):
                    S(box("AntennaBar", (ax_, ay_, h + 2.0 + k * 0.4),
                          (0.03, 0.9 - k * 0.22, 0.03), M['MetalDark']))
            if random.random() < 0.5:
                S(box("Chimney", (cx + side * 0.6, cy - w / 3, h + 0.7),
                      (0.55, 0.55, 1.4), bm, uv_mode='world', uv_scale=0.5))

            # ---- ground floor: shopfront or doorway ----
            shop = random.random() < 0.72
            if shop:
                fire_shop = burnt or random.random() < 0.16
                S(box("ShopGlass", (side * (FRONT - 0.05), cy, 1.55),
                      (0.1, w * 0.66, 2.7),
                      M['WindowFire'] if fire_shop else
                      (M['WindowLit'] if random.random() < 0.4 else M['WindowDark'])))
                for px in (-0.36, 0.36):  # pillars
                    S(box("ShopPillar", (side * (FRONT - 0.06), cy + px * w, 1.55),
                          (0.16, 0.34, 3.1), M['Stone'], uv_mode='world', uv_scale=0.5))
                S(box("ShopStep", (side * (FRONT - 0.35), cy, 0.09),
                      (0.7, w * 0.6, 0.18), M['Sidewalk'],
                      uv_mode='world', uv_scale=0.34))
                if fire_shop:
                    fire_spots.append((side * (FRONT - 0.7), cy, 0.6))
                if random.random() < 0.75:  # Persian neon sign
                    S(plane_facing("Sign", (side * (FRONT - 0.16), cy, 3.55),
                                   min(w * 0.72, 5.2), 1.15,
                                   signs[sign_i % len(signs)], (-side, 0, 0)))
                    sign_i += 1
                    S(box("SignBack", (side * (FRONT - 0.09), cy, 3.55),
                          (0.08, min(w * 0.72, 5.2) + 0.15, 1.3), M['MetalDark']))
                if random.random() < 0.6:  # awning
                    S(box("Awning", (side * (FRONT - 0.62), cy, 2.98),
                          (1.35, w * 0.68, 0.06),
                          M['Awning'] if side < 0 else M['AwningTeal'],
                          rot=(0, side * math.radians(20), 0)))
            else:
                S(box("Door", (side * (FRONT - 0.04), cy - w * 0.18, 1.25),
                      (0.1, 1.15, 2.5), M['Wood']))
                S(box("DoorFrame", (side * (FRONT - 0.02), cy - w * 0.18, 2.62),
                      (0.14, 1.5, 0.28), M['Trim']))
                S(sphere("DoorLamp", (side * (FRONT - 0.22), cy - w * 0.18, 2.95),
                         0.09, M['LampGlow'], seg=10, rings=8))
                S(box("GroundWindow", (side * (FRONT - 0.05), cy + w * 0.2, 1.7),
                      (0.1, 1.3, 1.7),
                      M['WindowLit'] if random.random() < 0.5 else M['WindowDark']))
                S(box("GroundWindowFrame", (side * (FRONT - 0.015), cy + w * 0.2, 1.7),
                      (0.07, 1.5, 1.9), M['Trim']))

            # ---- upper windows ----
            cols = max(2, int(w // 2.3))
            for c in range(cols):
                wy = y + (c + 0.5) * (w / cols)
                for f in range(1, floors):
                    wz = f * 3.0 + 1.55
                    if wz > h - 1.1:
                        continue
                    roll = random.random()
                    if burnt:
                        wm = M['WindowFire'] if roll < 0.34 else M['WindowDark']
                    else:
                        wm = (M['WindowFire'] if roll < 0.07 else
                              M['WindowLit'] if roll < 0.42 else M['WindowDark'])
                    S(box("WindowFrame", (side * (FRONT - 0.02), wy, wz),
                          (0.09, 1.14, 1.64), M['Trim']))
                    S(box("Window", (side * (FRONT - 0.055), wy, wz),
                          (0.08, 0.98, 1.48), wm))
                    S(box("Sill", (side * (FRONT - 0.1), wy, wz - 0.88),
                          (0.24, 1.3, 0.1), M['Trim']))
                    r2 = random.random()
                    if r2 < 0.16 and wm is not M['WindowFire']:
                        # balcony: slab + railing
                        bx = side * (FRONT - 0.42)
                        S(box("BalconySlab", (bx, wy, wz - 0.92), (0.85, 1.7, 0.12),
                              M['Stone'], uv_mode='world', uv_scale=0.5))
                        S(box("BalconyRailTop", (side * (FRONT - 0.82), wy, wz - 0.05),
                              (0.05, 1.7, 0.06), M['MetalDark']))
                        for k in range(7):
                            S(box("BalconyPost",
                                  (side * (FRONT - 0.82), wy - 0.78 + k * 0.26, wz - 0.48),
                                  (0.035, 0.035, 0.85), M['MetalDark']))
                        for sgn in (-1, 1):
                            S(box("BalconySideRail", (bx, wy + sgn * 0.83, wz - 0.05),
                                  (0.85, 0.05, 0.06), M['MetalDark']))
                    elif r2 < 0.30:
                        # AC unit under window
                        S(box("ACUnit", (side * (FRONT - 0.24), wy + 0.35, wz - 1.12),
                              (0.42, 0.78, 0.55), M['RustMetal'], bevel=0.02))
                    elif r2 < 0.40:
                        # shutters
                        for sgn in (-1, 1):
                            S(box("Shutter", (side * (FRONT - 0.06), wy + sgn * 0.78, wz),
                                  (0.05, 0.42, 1.5), M['Wood']))
            # drainpipe at segment edge
            py = y + 0.25
            S(cyl("Pipe", (side * (FRONT - 0.14), py, h / 2), 0.055, h,
                  M['RustMetal'], verts=8))
            S(cyl("PipeElbow", (side * (FRONT - 0.3), py, 0.35), 0.055, 0.5,
                  M['RustMetal'], rot=(0, math.radians(50) * side, 0), verts=8))
            y += w + random.uniform(0.0, 0.35)

    # ---- street lamps + Lamp empties ----
    lamp_i = 0
    for ly in range(-40, 44, 12):
        side = -1 if lamp_i % 2 == 0 else 1
        x = side * 4.85
        lamp_i += 1
        S(cyl("LampBase", (x, ly, 0.3), 0.17, 0.6, M['MetalDark'], verts=10))
        S(cyl("LampPole", (x, ly, 2.9), 0.065, 5.2, M['MetalDark'], verts=10))
        S(cyl_between("LampArm", (x, ly, 5.45), (x - side * 1.15, ly, 5.62),
                      0.05, M['MetalDark'], verts=8))
        bulb = (x - side * 1.25, ly, 5.42)
        S(cone("LampShade", (bulb[0], ly, 5.62), 0.36, 0.09, 0.28, M['MetalDark'],
               verts=12))
        S(sphere("LampBulb", bulb, 0.19, M['LampGlow'], seg=12, rings=9))
        street_empties.append(empty(f"Lamp{lamp_i}", bulb))

    # ---- overhead wires (catenary tubes) ----
    def wire(p1, p2, sag=1.1):
        cu = bpy.data.curves.new("Wire", 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = 0.018
        cu.bevel_resolution = 1
        cu.resolution_u = 10
        sp = cu.splines.new('POLY')
        sp.points.add(9)
        for i in range(10):
            t = i / 9
            p = Vector(p1).lerp(Vector(p2), t)
            p.z -= math.sin(t * math.pi) * sag
            sp.points[i].co = (*p, 1)
        o = bpy.data.objects.new("Wire", cu)
        scene.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target='MESH')
        return finish(bpy.context.active_object, M['Tire'])
    for wy, wz in ((-34, 8.5), (-18, 9.5), (-2, 8.0), (14, 10.0), (30, 8.8)):
        S(wire((-FRONT, wy, wz), (FRONT, wy + random.uniform(-2, 2), wz + random.uniform(-1, 1))))
        S(wire((-FRONT, wy + 1.2, wz + 0.7), (FRONT, wy - 1.0, wz - 0.4), sag=1.4))

    # ---- wrecked cars ----
    def car(cx, cy, ang_deg, body_mat, burnt=False, flip=False):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        def P(lx, ly):
            return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)
        def part(name, lx, ly, lz, dims, material, bevel=0.0, extra_rot=0.0):
            px, py = P(lx, ly)
            return S(box(name, (px, py, lz), dims, material,
                         rot=(0, 0, ang + extra_rot), bevel=bevel))
        part("CarBody", 0, 0, 0.58, (1.82, 4.45, 0.66),
             M['Charred'] if burnt else body_mat, bevel=0.09)
        part("CarCabin", 0, -0.25, 1.16, (1.62, 2.15, 0.58), M['WindowDark'], bevel=0.09)
        part("CarRoof", 0, -0.25, 1.48, (1.66, 2.0, 0.09),
             M['Charred'] if burnt else body_mat, bevel=0.03)
        part("CarHood", 0, 1.95, 0.86, (1.7, 0.85, 0.1),
             M['Charred'] if burnt else body_mat,
             extra_rot=math.radians(7) if burnt else 0.0)
        part("CarTrunk", 0, -2.0, 0.88, (1.72, 0.6, 0.12),
             M['Charred'] if burnt else body_mat)
        part("CarBumperF", 0, 2.32, 0.42, (1.86, 0.22, 0.3), M['MetalDark'], bevel=0.04)
        part("CarBumperR", 0, -2.32, 0.42, (1.86, 0.22, 0.3), M['MetalDark'], bevel=0.04)
        for sgn in (-1, 1):
            part("Headlight", sgn * 0.62, 2.24, 0.72, (0.42, 0.08, 0.2),
                 M['LampGlow'] if (not burnt and sgn < 0) else M['WindowDark'])
            part("Taillight", sgn * 0.62, -2.24, 0.74, (0.42, 0.08, 0.18),
                 M['FireGlow'] if not burnt else M['Charred'])
            part("DoorLine", sgn * 0.92, 0.15, 0.62, (0.03, 1.05, 0.55), M['MetalDark'])
            part("Mirror", sgn * 1.0, 0.82, 1.18, (0.2, 0.1, 0.14), M['MetalDark'])
        for wx, wy in ((-0.86, 1.45), (0.86, 1.45), (-0.86, -1.45), (0.86, -1.45)):
            px, py = P(wx, wy)
            S(cyl("Wheel", (px, py, 0.35), 0.35, 0.25, M['Tire'],
                  rot=(0, math.radians(90), ang), verts=16))
            S(cyl("Hubcap", (px, py, 0.35), 0.17, 0.27, M['RustMetal'],
                  rot=(0, math.radians(90), ang), verts=12))
        if burnt:
            fire_spots.append((cx, cy, 1.1))
            S(sphere("Coals", (cx, cy, 0.95), 0.55, M['FireGlow'],
                     scale=(1.4, 2.2, 0.5), seg=12, rings=8))
    car(-1.9, -14, 18, M['CarBody'], burnt=True)
    car(2.1, 6, -9, M['CarBodyBlue'])
    car(-2.2, 26, 6, M['CarBodyGrey'])
    car(1.6, -33, -24, M['CarBody'], burnt=False)

    # ---- props: crates, barrels, dumpster, bins, cones, hydrant ----
    for _ in range(22):
        side = random.choice((-1, 1))
        x = side * random.uniform(4.15, 4.95)
        y = random.uniform(-42, 42)
        s = random.uniform(0.55, 1.05)
        S(box("Crate", (x, y, 0.15 + s / 2), (s, s, s), M['Wood'],
              rot=(0, 0, random.uniform(0, 3)), bevel=0.02,
              uv_mode='world', uv_scale=0.8))
        if random.random() < 0.45:
            s2 = s * 0.72
            S(box("CrateTop", (x, y, 0.15 + s + s2 / 2), (s2, s2, s2), M['Wood'],
                  rot=(0, 0, random.uniform(0, 3)), bevel=0.02,
                  uv_mode='world', uv_scale=0.8))
    barrel_fire_done = False
    for _ in range(16):
        side = random.choice((-1, 1))
        x = side * random.uniform(3.95, 4.9)
        y = random.uniform(-42, 42)
        tipped = random.random() < 0.18
        if tipped:
            S(cyl("BarrelTipped", (x, y, 0.33), 0.32, 0.92, M['RustMetal'],
                  rot=(math.radians(90), 0, random.uniform(0, 3)), verts=14))
        else:
            S(cyl("Barrel", (x, y, 0.61), 0.32, 0.92, M['RustMetal'], verts=14))
            S(cyl("BarrelRim", (x, y, 1.02), 0.335, 0.07, M['MetalDark'], verts=14))
            S(cyl("BarrelRim", (x, y, 0.45), 0.335, 0.06, M['MetalDark'], verts=14))
            if not barrel_fire_done and y < -4:
                barrel_fire_done = True
                fire_spots.append((x, y, 1.15))
                S(sphere("BarrelCoals", (x, y, 1.1), 0.26, M['FireGlow'],
                         scale=(1, 1, 0.45), seg=10, rings=7))
    # dumpster
    S(box("Dumpster", (4.35, -24, 0.85), (1.5, 2.6, 1.4), M['RustMetal'], bevel=0.04,
          uv_mode='world', uv_scale=0.6))
    S(box("DumpsterLid", (4.35, -24.7, 1.72), (1.5, 1.25, 0.08), M['MetalDark'],
          rot=(math.radians(-14), 0, 0)))
    S(box("DumpsterLid", (4.35, -23.3, 1.6), (1.5, 1.25, 0.08), M['MetalDark']))
    for _ in range(8):  # trash bins
        side = random.choice((-1, 1))
        S(cyl("TrashBin", (side * 4.9, random.uniform(-40, 40), 0.55), 0.3, 0.85,
              M['MetalDark'], verts=12))
    for _ in range(9):  # traffic cones (some knocked over)
        x, y = random.uniform(-3.2, 3.2), random.uniform(-40, 40)
        if random.random() < 0.35:
            S(cone("ConeTipped", (x, y, 0.16), 0.19, 0.03, 0.62, M['ConeOrange'],
                   rot=(math.radians(88), 0, random.uniform(0, 3)), verts=12))
        else:
            S(cone("Cone", (x, y, 0.33), 0.19, 0.035, 0.62, M['ConeOrange'], verts=12))
            S(cyl("ConeStripe", (x, y, 0.36), 0.115, 0.13, M['Trim'], verts=12))
            S(box("ConeBase", (x, y, 0.03), (0.42, 0.42, 0.05), M['ConeOrange']))
    # hydrant
    S(cyl("Hydrant", (-4.8, 12, 0.45), 0.17, 0.65, M['CarBody'], verts=10))
    S(sphere("HydrantTop", (-4.8, 12, 0.82), 0.17, M['CarBody'],
             scale=(1, 1, 0.7), seg=10, rings=8))
    S(cyl("HydrantCap", (-4.8, 12, 0.55), 0.09, 0.44, M['RustMetal'],
          rot=(0, math.radians(90), 0), verts=8))
    # debris + rubble piles
    for _ in range(46):
        S(box("Debris", (random.uniform(-4.6, 4.6), random.uniform(-43, 43), 0.09),
              (random.uniform(0.25, 1.1), random.uniform(0.2, 0.7), 0.17),
              random.choice([M['Brick'], M['Stone'], M['Charred']]),
              rot=(0, 0, random.uniform(0, 3)), uv_mode='world', uv_scale=0.7))
    for _ in range(10):
        x = random.choice((-1, 1)) * random.uniform(3.6, 4.8)
        y = random.uniform(-42, 42)
        S(sphere("Rubble", (x, y, 0.12), random.uniform(0.55, 1.0), M['Stone'],
                 scale=(1.2, 1.4, 0.42), seg=10, rings=7))
    # planks leaning / scattered
    for _ in range(12):
        S(box("Plank", (random.uniform(-4.4, 4.4), random.uniform(-42, 42), 0.07),
              (0.28, random.uniform(1.4, 2.6), 0.06), M['Wood'],
              rot=(0, 0, random.uniform(0, 3)), uv_mode='world', uv_scale=0.8))

    # ---- barricade at far end (Blender y=-42.5 = Unity z=+42.5) ----
    by = -42.5
    for row in range(3):
        for i in range(11):
            x = -4.6 + i * 0.92 + (0.4 if row % 2 else 0)
            if x > 4.8:
                continue
            S(sphere("Sandbag", (x, by + random.uniform(-0.08, 0.08), 0.28 + row * 0.34),
                     0.34, M['Sandbag'], scale=(1.35, 0.85, 0.62), seg=10, rings=7))
    for i in range(6):  # planks + barrier boards on top
        x = -4.0 + i * 1.6
        S(box("BarricadePlank", (x, by - 0.25, 1.55), (1.5, 0.09, 0.5), M['Wood'],
              rot=(0, 0, random.uniform(-0.1, 0.1)), uv_mode='world', uv_scale=0.8))
        S(box("BarricadePost", (x, by - 0.3, 0.9), (0.14, 0.14, 1.9), M['Wood']))
    S(box("BarrierStripe", (0, by - 0.32, 1.58), (9.6, 0.06, 0.3), M['ConeOrange']))
    for x in (-3.4, 3.4):
        S(cyl("BarricadeBarrel", (x, by + 0.75, 0.61), 0.32, 0.92, M['RustMetal'], verts=14))
    fire_spots.append((2.6, by + 1.1, 0.7))
    S(sphere("BarricadeCoals", (2.6, by + 1.1, 0.35), 0.5, M['FireGlow'],
             scale=(1.5, 1.1, 0.55), seg=12, rings=8))
    # low rubble barrier near spawn end
    for i in range(7):
        S(sphere("SpawnRubble", (-4.2 + i * 1.4, 44.2, 0.25), 0.7, M['Stone'],
                 scale=(1.2, 0.9, 0.55), seg=10, rings=7))

    # fire empties (dedupe-ish, cap 8, sorted far->near)
    fire_spots = sorted(fire_spots, key=lambda p: p[1])[:8]
    for i, p in enumerate(fire_spots, 1):
        street_empties.append(empty(f"Fire{i}", p))

    # join street meshes by material (keeps draw calls low, empties separate)
    def join_by_material(objs, prefix):
        by = {}
        for o in objs:
            key = o.data.materials[0].name if o.data.materials else "None"
            by.setdefault(key, []).append(o)
        out = []
        for key, lst in sorted(by.items()):
            out.append(join_objects(lst, f"{prefix}_{key}", origin=(0, 0, 0)))
        return out
    street_objs = join_by_material(street, "Street") + street_empties

    # ==================================================================
    # ZOMBIE — height 1.80, feet at Z=0, faces -Y in Blender = +Z Unity.
    # Character's left = +X.  Separate objects with joint origins.
    # ==================================================================
    zparts = {k: [] for k in ("Head", "Torso", "ArmL", "ArmR", "LegL", "LegR")}
    def Z(part, o):
        zparts[part].append(o); return o

    # --- torso (origin at hip joint) ---
    Z("Torso", box("Chest", (0, -0.02, 1.24), (0.5, 0.3, 0.56), M['ZombieCloth'],
                   rot=(math.radians(9), 0, math.radians(2)), bevel=0.07))
    Z("Torso", box("Pelvis", (0, 0.01, 0.97), (0.43, 0.28, 0.3), M['ZombieClothRed'],
                   bevel=0.06))
    Z("Torso", box("Belt", (0, 0.0, 1.08), (0.46, 0.31, 0.09), M['Hair'], bevel=0.02))
    Z("Torso", box("BeltBuckle", (0, -0.165, 1.08), (0.11, 0.03, 0.07), M['RustMetal']))
    # torn shirt flap + exposed wound on chest (front = -Y)
    Z("Torso", box("ChestWound", (0.11, -0.185, 1.3), (0.2, 0.035, 0.3), M['Blood'],
                   rot=(math.radians(9), 0, math.radians(-8)), bevel=0.015))
    Z("Torso", box("TornFlap", (-0.14, -0.19, 1.12), (0.2, 0.03, 0.34),
                   M['ZombieCloth'], rot=(math.radians(22), 0, math.radians(14))))
    Z("Torso", box("Strap", (0, -0.175, 1.28), (0.09, 0.03, 0.62), M['Hair'],
                   rot=(math.radians(9), 0, math.radians(38))))
    Z("Torso", sphere("BellySkin", (-0.1, -0.15, 1.13), 0.11, M['ZombieSkin'],
                      scale=(1.1, 0.45, 1.3), seg=12, rings=9))
    for sgn in (-1, 1):  # shoulder pads of shirt
        Z("Torso", sphere("Shoulder", (sgn * 0.26, -0.01, 1.4), 0.115,
                          M['ZombieCloth'], scale=(1, 1, 0.9), seg=12, rings=9))

    # --- head (origin at neck joint z=1.44) ---
    Z("Head", cyl("Neck", (0, -0.02, 1.47), 0.07, 0.18, M['ZombieSkin'],
                  rot=(math.radians(10), 0, 0), verts=10))
    Z("Head", sphere("Skull", (0, -0.03, 1.625), 0.185, M['ZombieSkin'],
                     scale=(0.9, 0.98, 1.02), seg=18, rings=13))
    Z("Head", box("Brow", (0, -0.185, 1.685), (0.24, 0.07, 0.07), M['ZombieSkin'],
                  rot=(math.radians(12), 0, 0), bevel=0.02))
    Z("Head", cone("Nose", (0, -0.215, 1.6), 0.035, 0.012, 0.09, M['ZombieSkin'],
                   rot=(math.radians(-100), 0, 0), verts=8))
    for sgn in (-1, 1):
        Z("Head", sphere("Eye", (sgn * 0.068, -0.185, 1.645), 0.027, M['EyeGlow'],
                         seg=10, rings=8))
        Z("Head", sphere("Ear", (sgn * 0.165, -0.02, 1.62), 0.05, M['ZombieSkin'],
                         scale=(0.4, 0.8, 1.1), seg=10, rings=8))
        Z("Head", sphere("Cheek", (sgn * 0.11, -0.14, 1.55), 0.07, M['ZombieSkin'],
                         scale=(0.9, 0.6, 1.0), seg=10, rings=8))
    # open jaw + teeth
    Z("Head", box("Jaw", (0, -0.1, 1.455), (0.19, 0.2, 0.09), M['ZombieSkin'],
                  rot=(math.radians(-24), 0, 0), bevel=0.03))
    Z("Head", box("MouthDark", (0, -0.165, 1.52), (0.15, 0.05, 0.09), M['Blood']))
    for i in range(6):
        x = -0.0625 + i * 0.025
        Z("Head", box("ToothUpper", (x, -0.185, 1.535), (0.02, 0.02, 0.045),
                      M['Teeth']))
        Z("Head", box("ToothLower", (x, -0.175, 1.475), (0.018, 0.018, 0.035),
                      M['Teeth'], rot=(math.radians(-24), 0, 0)))
    # hair: cap + hanging strands
    Z("Head", sphere("HairCap", (0, 0.015, 1.71), 0.19, M['Hair'],
                     scale=(0.94, 1.0, 0.78), seg=16, rings=11))
    for i, hx in enumerate((-0.13, -0.07, 0.0, 0.08, 0.14)):
        Z("Head", box("HairStrand", (hx, -0.13 + abs(hx) * 0.35, 1.66),
                      (0.045, 0.03, 0.3 - abs(hx) * 0.5), M['Hair'],
                      rot=(math.radians(8), 0, math.radians(hx * 60))))
    Z("Head", sphere("FaceWound", (0.13, -0.13, 1.57), 0.055, M['Blood'],
                     scale=(0.8, 0.4, 1.2), seg=10, rings=8))

    # --- arms reaching forward (-Y), elbows bent, clawed fingers ---
    def arm(part, sgn, droop):
        sh = (sgn * 0.27, -0.02, 1.38)
        el = (sgn * 0.36, -0.36, 1.24 - droop)
        wr = (sgn * 0.31, -0.64, 1.16 - droop)
        Z(part, cyl_between("UpperArm", sh, el, 0.093, M['ZombieCloth'], verts=11))
        Z(part, sphere("Elbow", el, 0.078, M['ZombieSkin'], seg=11, rings=8))
        Z(part, cyl_between("Forearm", el, wr, 0.068, M['ZombieSkin'], verts=11))
        Z(part, sphere("Hand", (wr[0], wr[1] - 0.07, wr[2] - 0.02), 0.085,
                       M['ZombieSkin'], scale=(0.95, 1.25, 0.62), seg=12, rings=9))
        for i in range(4):  # fingers curling down/forward
            fx = wr[0] + (i - 1.5) * 0.042
            base = (fx, wr[1] - 0.15, wr[2] - 0.03)
            tip = (fx + (i - 1.5) * 0.012, wr[1] - 0.27, wr[2] - 0.13)
            Z(part, cyl_between("Finger", base, tip, 0.016, M['ZombieSkin'], verts=7))
            Z(part, cone("Claw", (tip[0], tip[1] - 0.025, tip[2] - 0.02),
                         0.013, 0.001, 0.055, M['Teeth'],
                         rot=(math.radians(130), 0, 0), verts=7))
        Z(part, cyl_between("Thumb", (wr[0] - sgn * 0.07, wr[1] - 0.1, wr[2] - 0.02),
                            (wr[0] - sgn * 0.13, wr[1] - 0.2, wr[2] - 0.09),
                            0.018, M['ZombieSkin'], verts=7))
        # torn sleeve cuff
        Z(part, cyl_between("SleeveCuff",
                            (sgn * 0.345, -0.3, 1.27 - droop),
                            (sgn * 0.355, -0.38, 1.23 - droop),
                            0.1, M['ZombieClothRed'], verts=11))
    arm("ArmL", +1, 0.0)    # character left = +X
    arm("ArmR", -1, 0.09)   # right arm droops lower

    # --- legs mid-stride (left forward) ---
    def leg(part, sgn, forward):
        hip = (sgn * 0.13, 0.0, 0.94)
        if forward:
            knee = (sgn * 0.16, -0.2, 0.52)
            ankle = (sgn * 0.17, -0.27, 0.1)
            shoe_c = (sgn * 0.17, -0.36, 0.05)
        else:
            knee = (sgn * 0.15, 0.1, 0.54)
            ankle = (sgn * 0.16, 0.24, 0.13)
            shoe_c = (sgn * 0.16, 0.17, 0.06)
        Z(part, cyl_between("Thigh", hip, knee, 0.108, M['ZombieClothRed'], verts=11))
        Z(part, sphere("Knee", knee, 0.09, M['ZombieClothRed'], seg=11, rings=8))
        Z(part, cyl_between("Shin", knee, ankle, 0.078, M['ZombieClothRed'], verts=11))
        Z(part, box("Shoe", shoe_c, (0.15, 0.34, 0.1), M['Hair'],
                    rot=(math.radians(4 if forward else -14), 0, 0), bevel=0.03))
        Z(part, box("ShoeToe", (shoe_c[0], shoe_c[1] - 0.15, 0.04),
                    (0.14, 0.12, 0.07), M['Tire'], bevel=0.025))
        # torn trouser patch showing skin
        mid = ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 - 0.09,
               (hip[2] + knee[2]) / 2)
        Z(part, sphere("LegWound", mid, 0.07, M['Blood'],
                       scale=(0.9, 0.4, 1.3), seg=10, rings=8))
    leg("LegL", +1, True)
    leg("LegR", -1, False)

    zombie_joints = {
        "Head": (0, -0.02, 1.44), "Torso": (0, 0, 0.94),
        "ArmL": (0.27, -0.02, 1.38), "ArmR": (-0.27, -0.02, 1.38),
        "LegL": (0.13, 0, 0.94), "LegR": (-0.13, 0, 0.94),
    }
    zombie_objs = [join_objects(zparts[k], k, origin=zombie_joints[k])
                   for k in ("Head", "Torso", "ArmL", "ArmR", "LegL", "LegR")]

    # ==================================================================
    # GUN — viewmodel assault rifle. Origin at grip (0,0,0), barrel -Y
    # in Blender = +Z in Unity. Total length 0.85 (y -0.65..+0.20).
    # ==================================================================
    gparts = {k: [] for k in ("Receiver", "Barrel", "Magazine",
                              "Stock", "Sight", "Hand")}
    def G(part, o):
        gparts[part].append(o); return o

    G("Receiver", box("ReceiverBody", (0, -0.08, 0.06), (0.07, 0.5, 0.125),
                      M['GunMetal'], bevel=0.016))
    G("Receiver", box("TopRail", (0, -0.1, 0.135), (0.045, 0.44, 0.025), M['GunMetal']))
    for i in range(9):  # rail slots
        G("Receiver", box("RailSlot", (0, -0.29 + i * 0.048, 0.152),
                          (0.055, 0.02, 0.014), M['MetalDark']))
    G("Receiver", box("EjectionPort", (0.037, -0.16, 0.075), (0.008, 0.13, 0.05),
                      M['MetalDark']))
    G("Receiver", cyl("Selector", (0.045, 0.02, 0.045), 0.016, 0.03, M['MetalDark'],
                      rot=(0, math.radians(90), 0), verts=10))
    G("Receiver", box("ChargingHandle", (0, 0.185, 0.1), (0.09, 0.035, 0.03),
                      M['MetalDark'], bevel=0.01))
    G("Receiver", box("Grip", (0, 0.025, -0.105), (0.055, 0.085, 0.21), M['GunGrip'],
                      rot=(math.radians(16), 0, 0), bevel=0.02))
    G("Receiver", torus("TriggerGuard", (0, -0.085, -0.045), 0.045, 0.008,
                        M['GunMetal'], rot=(0, math.radians(90), 0)))
    G("Receiver", box("Trigger", (0, -0.07, -0.04), (0.014, 0.02, 0.07),
                      M['MetalDark'], rot=(math.radians(18), 0, 0)))
    G("Receiver", box("MagWell", (0, -0.17, -0.03), (0.06, 0.11, 0.09),
                      M['GunMetal'], rot=(math.radians(-8), 0, 0), bevel=0.012))
    for sgn in (-1, 1):  # receiver pins
        G("Receiver", cyl("Pin", (sgn * 0.037, -0.02, 0.05), 0.011, 0.012,
                          M['RustMetal'], rot=(0, math.radians(90), 0), verts=8))

    G("Barrel", box("Handguard", (0, -0.4, 0.055), (0.078, 0.27, 0.095),
                    M['GunGrip'], bevel=0.018))
    for i in range(5):  # handguard vents
        for sgn in (-1, 1):
            G("Barrel", box("Vent", (sgn * 0.041, -0.5 + i * 0.05, 0.055),
                            (0.006, 0.028, 0.04), M['MetalDark']))
    G("Barrel", cyl("BarrelTube", (0, -0.565, 0.085), 0.019, 0.17, M['GunMetal'],
                    rot=(math.radians(90), 0, 0), verts=12))
    G("Barrel", cyl("MuzzleBrake", (0, -0.625, 0.085), 0.03, 0.06, M['MetalDark'],
                    rot=(math.radians(90), 0, 0), verts=12))
    for i in range(3):
        G("Barrel", box("MuzzleSlot", (0, -0.64 + i * 0.018, 0.085),
                        (0.066, 0.008, 0.02), M['Tire']))
    G("Barrel", box("GasBlock", (0, -0.525, 0.1), (0.045, 0.05, 0.07), M['GunMetal'],
                    bevel=0.01))
    G("Barrel", box("Foregrip", (0, -0.44, -0.045), (0.05, 0.07, 0.13), M['GunGrip'],
                    rot=(math.radians(-10), 0, 0), bevel=0.018))

    # curved magazine (3 angled segments)
    mag_segs = [(-0.175, -0.11, -6), (-0.2, -0.2, -14), (-0.24, -0.285, -24)]
    for my, mz, tilt in mag_segs:
        G("Magazine", box("MagSegment", (0, my, mz), (0.052, 0.095, 0.11),
                          M['GunMetal'], rot=(math.radians(tilt), 0, 0), bevel=0.012))
    G("Magazine", box("MagBase", (0, -0.265, -0.335), (0.06, 0.11, 0.03),
                      M['MetalDark'], rot=(math.radians(-24), 0, 0), bevel=0.01))
    for i in range(3):  # magazine ribs
        G("Magazine", box("MagRib", (0, -0.185 - i * 0.03, -0.15 - i * 0.075),
                          (0.058, 0.1, 0.016), M['MetalDark'],
                          rot=(math.radians(-10 - i * 7), 0, 0)))

    G("Stock", box("StockBody", (0, 0.115, 0.035), (0.058, 0.17, 0.115),
                   M['GunGrip'], rot=(math.radians(4), 0, 0), bevel=0.02))
    G("Stock", box("CheekRest", (0, 0.12, 0.105), (0.062, 0.15, 0.035),
                   M['GunGrip'], bevel=0.014))
    G("Stock", box("ButtPlate", (0, 0.19, 0.02), (0.062, 0.025, 0.17),
                   M['Tire'], bevel=0.012))
    G("Stock", cyl("BufferTube", (0, 0.06, 0.075), 0.024, 0.1, M['GunMetal'],
                   rot=(math.radians(90), 0, 0), verts=10))

    G("Sight", box("SightMount", (0, -0.12, 0.165), (0.05, 0.09, 0.035), M['GunMetal']))
    G("Sight", box("SightHousing", (0, -0.12, 0.215), (0.062, 0.13, 0.075),
                   M['GunMetal'], bevel=0.014))
    G("Sight", cyl("SightLensFront", (0, -0.19, 0.215), 0.026, 0.012, M['SightGlow'],
                   rot=(math.radians(90), 0, 0), verts=14))
    G("Sight", cyl("SightLensRear", (0, -0.05, 0.215), 0.024, 0.012, M['WindowDark'],
                   rot=(math.radians(90), 0, 0), verts=14))
    G("Sight", cyl("SightKnob", (0.045, -0.12, 0.23), 0.018, 0.03, M['MetalDark'],
                   rot=(0, math.radians(90), 0), verts=10))
    G("Sight", cyl("SightKnobTop", (0, -0.12, 0.265), 0.016, 0.025, M['MetalDark'],
                   verts=10))

    # hand wrapped around grip
    G("Hand", sphere("Palm", (0.012, 0.045, -0.115), 0.062, M['HandSkin'],
                     scale=(0.85, 1.05, 1.35), seg=13, rings=10))
    for i in range(4):  # fingers across front of grip
        G("Hand", cyl("FingerWrap", (0.0, -0.028, -0.055 - i * 0.042), 0.0175, 0.085,
                      M['HandSkin'], rot=(0, math.radians(90), math.radians(6)),
                      verts=9))
    G("Hand", cyl_between("ThumbWrap", (0.05, 0.02, -0.05), (-0.01, -0.045, -0.09),
                          0.019, M['HandSkin'], verts=9))
    G("Hand", box("SleeveCuff", (0.02, 0.09, -0.21), (0.11, 0.12, 0.1),
                  M['ZombieCloth'], rot=(math.radians(16), 0, 0), bevel=0.03))

    gun_objs = [join_objects(gparts[k], k, origin=(0, 0, 0))
                for k in ("Receiver", "Barrel", "Magazine", "Stock", "Sight", "Hand")]

    # ==================================================================
    # Export FBX (Unity convention) + stats
    # ==================================================================
    groups = {"street": street_objs, "zombie": zombie_objs, "gun": gun_objs}
    build_stats = {}
    for name, objs in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        path = os.path.join(MODELS, name + ".fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True,
            axis_forward='-Z', axis_up='Y',
            apply_unit_scale=True, bake_space_transform=False,
            object_types={'MESH', 'EMPTY'},
            use_mesh_modifiers=True, mesh_smooth_type='FACE',
            use_tspace=False, path_mode='RELATIVE', embed_textures=False,
            add_leaf_bones=False)
        mn, mx = bbox_of(objs)
        mats = sorted({m.name for o in objs if o.type == 'MESH'
                       for m in o.data.materials if m})
        build_stats[name] = {
            "path": path, "bytes": os.path.getsize(path),
            "tris": tris_of(objs),
            "objects": [o.name for o in objs],
            "materials": mats,
            "bbox_blender": (tuple(mn), tuple(mx)),
        }
        print(f"EXPORTED {name}: tris={build_stats[name]['tris']} "
              f"bytes={build_stats[name]['bytes']} "
              f"bbox={tuple(round(v,2) for v in mn)}..{tuple(round(v,2) for v in mx)}")

    # ==================================================================
    # Preview render: street + zombie, rainy night mood
    # ==================================================================
    for o in gun_objs:
        o.hide_render = True
    for o in zombie_objs:  # stand in the street, facing camera (-Y)
        o.location = o.location + Vector((0.9, -7.5, 0))
    world = bpy.data.worlds.new("Night")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.012, 0.02, 0.045, 1)
    bg.inputs[1].default_value = 0.55
    def add_light(name, loc, energy, color, radius=0.4):
        ld = bpy.data.lights.new(name, 'POINT')
        ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        scene.collection.objects.link(lo)
        return lo
    add_light("LampLightA", (-3.6, -16, 5.4), 900, (1.0, 0.6, 0.28))
    add_light("LampLightB", (3.6, -4, 5.4), 700, (1.0, 0.62, 0.3))
    add_light("FireLight", (-1.9, -14, 1.6), 650, (1.0, 0.36, 0.08), 0.9)
    add_light("FillBlue", (0, -20, 7), 350, (0.35, 0.5, 0.9), 2.0)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 32
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = (4.6, -16.5, 2.7)
    direction = Vector((-0.4, 2.0, 2.2)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(TOOLS, "preview.png")
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'Medium High Contrast'
    # EEVEE needs libEGL (absent in this VM) and crashes headless; use Cycles.
    preview_ok = False
    if "--no-preview" not in sys.argv:
        try:
            scene.render.engine = 'CYCLES'
            scene.cycles.samples = 16
            scene.cycles.device = 'CPU'
            scene.cycles.use_denoising = False
            scene.cycles.use_light_tree = False
            scene.cycles.max_bounces = 3
            scene.cycles.diffuse_bounces = 1
            scene.cycles.glossy_bounces = 1
            scene.render.resolution_x = 720
            scene.render.resolution_y = 405
            bpy.ops.render.render(write_still=True)
            preview_ok = os.path.exists(scene.render.filepath)
            print("PREVIEW CYCLES", preview_ok, flush=True)
        except Exception as e:
            print("PREVIEW FAILED", e, flush=True)

    # ==================================================================
    # Verification: re-import each FBX, check names / bbox / origins
    # ==================================================================
    def unity_pt(p):  # Blender (x,y,z) -> Unity (x,z,-y)
        return (p[0], p[2], -p[1])
    verify = {}
    for name in groups:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path = os.path.join(MODELS, name + ".fbx")
        bpy.ops.import_scene.fbx(filepath=path)
        objs = list(bpy.context.scene.objects)
        mn, mx = bbox_of(objs)
        umn = (mn.x, mn.z, -mx.y)
        umx = (mx.x, mx.z, -mn.y)
        verify[name] = {
            "objects": [(o.name, o.type, tuple(round(v, 3) for v in o.location))
                        for o in objs],
            "tris": tris_of(objs),
            "bbox_blender": (tuple(mn), tuple(mx)),
            "bbox_unity": (umn, umx),
            "size_unity": tuple(umx[i] - umn[i] for i in range(3)),
        }
        print(f"VERIFY {name}: objects={[o.name for o in objs]} "
              f"tris={verify[name]['tris']} "
              f"unity_size={tuple(round(v,2) for v in verify[name]['size_unity'])} "
              f"unity_bbox={tuple(round(v,2) for v in umn)}..{tuple(round(v,2) for v in umx)}")

    # ==================================================================
    # README-models.txt
    # ==================================================================
    tex_files = sorted(f for f in os.listdir(TEXTURES) if f.endswith(".png"))
    lines = []
    A = lines.append
    A("باران سیاه (Black Rain) — models & textures for Unity Android FPS")
    A("=" * 72)
    A("")
    A("Regenerate everything (textures + FBX + preview + this file):")
    A("    python3 Tools/make_models.py")
    A("    (uses PIL/numpy for textures, then Blender 4.2 headless for models)")
    A("")
    A("Unity import: default FBX settings. Bake Axis Conversion OFF, scale 1")
    A("(1 unit = 1 metre). Materials are named after their textures")
    A("(Brick -> brick.png, WindowLit -> window_lit.png, ...); assign the")
    A("PNGs from Assets/Textures to the matching materials. Emissive")
    A("materials to enable in Unity: WindowLit, WindowFire, SignCafe,")
    A("SignHotel, SignBakery, EyeGlow, LampGlow, FireGlow, SightGlow.")
    A("Puddle wants smoothness ~0.95 / metallic ~0.6 for wet reflections.")
    A("")
    A("Orientation (FBX axis_forward=-Z, axis_up=Y; Blender (x,y,z) ->")
    A("Unity (x,z,-y)):")
    A("  street : length along Unity Z (90 m), width X (16 m), origin at")
    A("           street centre on the ground. Barricade/far end at Unity")
    A("           z = +42.5, spawn end at z = -45. Building fronts |x|=5.3.")
    A("  zombie : faces Unity +Z, height 1.80 m, feet at y=0. Child object")
    A("           origins sit at the joints (see below) for procedural")
    A("           walk/attack animation by rotating Head/ArmL/ArmR/LegL/LegR.")
    A("  gun    : barrel points Unity +Z, origin at the grip, length 0.85 m")
    A("           (muzzle z=+0.65, butt z=-0.20). All part origins = grip.")
    A("")
    for name in ("street", "zombie", "gun"):
        st, vf = build_stats[name], verify[name]
        A(f"--- {name}.fbx  ({st['bytes']} bytes, {vf['tris']} tris after re-import) ---")
        A("  Unity size (x,y,z): " +
          " x ".join(f"{v:.2f}" for v in vf["size_unity"]) + " m")
        A("  Unity bbox min: " + str(tuple(round(v, 2) for v in vf["bbox_unity"][0])) +
          "  max: " + str(tuple(round(v, 2) for v in vf["bbox_unity"][1])))
        A("  Objects (name, type, origin in Blender coords; Unity origin = (x,z,-y)):")
        for oname, otype, loc in vf["objects"]:
            A(f"    {oname}  [{otype}]  origin={loc}  unity_origin={unity_pt(loc)}")
        A("  Materials: " + ", ".join(st["materials"]))
        A("")
    A("Zombie joint origins (Unity coords, metres):")
    for k, v in zombie_joints.items():
        A(f"  {k}: {tuple(round(c, 3) for c in unity_pt(v))}")
    A("")
    A("Street empties: Lamp1..LampN sit at lamp bulbs (attach PointLights),")
    A("Fire1..FireN sit at fire spots (attach particle systems + flicker")
    A("lights). Positions are listed with the street objects above.")
    A("")
    A(f"Textures ({len(tex_files)} PNGs in Assets/Textures):")
    for f in tex_files:
        A(f"  {f}  ({os.path.getsize(os.path.join(TEXTURES, f))} bytes)")
    A("")
    A("UVs: buildings/road/sidewalk/crates use world-space planar UVs so")
    A("textures tile at a consistent real-world scale; windows, signs,")
    A("awnings and shopfronts use 0..1 face UVs (full texture per quad).")
    A("Persian signs read کافه باران / هتل ستاره / نانوایی and are placed")
    A("so the text is not mirrored from the street.")
    with open(os.path.join(TOOLS, "README-models.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("README WRITTEN, preview_ok =", preview_ok)
    print("ALL DONE")
