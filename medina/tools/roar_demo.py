#!/usr/bin/env python3
"""Шаблон B: «бумажный коллаж-объяснение» (бежевая бумага + красные стикеры), демо 9:16.

Камера едет вниз по длинному листу, линия от руки соединяет шаги,
каждый шаг выпрыгивает красным стикером-иконкой.
Запуск: python3 roar_demo.py OUT.mp4 [STILLS_DIR]
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_demo import W, H, ease_out, ease_back, prog, clamp  # noqa: E402
from collage_demo import paper_texture, with_shadow, f_sans, f_hand  # noqa: E402

FPS = 30
CH = 4400  # высота «листа»
BEIGE = (232, 226, 213)
RED = (196, 30, 42)
RED_D = (140, 18, 28)
INK = (22, 20, 20)
WHITE = (255, 255, 255)


# ---------- иконки ----------
def icon_glyph(kind, s=200):
    g = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    c = s / 2
    if kind == "chat":
        d.rounded_rectangle([30, 40, 170, 135], 26, fill=WHITE)
        d.polygon([(60, 130), (55, 170), (95, 132)], fill=WHITE)
        for i in range(3):
            d.ellipse([62 + i * 30, 80, 80 + i * 30, 98], fill=RED)
    elif kind == "video":
        d.rounded_rectangle([25, 60, 135, 140], 18, fill=WHITE)
        d.polygon([(140, 100), (178, 68), (178, 132)], fill=WHITE)
        d.ellipse([60, 85, 90, 115], fill=RED)
    elif kind == "doc":
        d.polygon([(50, 25), (125, 25), (155, 55), (155, 175), (50, 175)], fill=WHITE)
        d.polygon([(125, 25), (125, 55), (155, 55)], fill=(235, 190, 190))
        for i in range(4):
            d.rectangle([68, 75 + i * 24, 138 - (i == 3) * 30, 84 + i * 24], fill=RED)
    elif kind == "key":
        d.ellipse([28, 60, 108, 140], outline=WHITE, width=20)
        d.rectangle([100, 90, 175, 110], fill=WHITE)
        d.rectangle([140, 108, 155, 135], fill=WHITE)
        d.rectangle([162, 108, 175, 128], fill=WHITE)
    elif kind == "heart":
        d.ellipse([35, 50, 105, 120], fill=WHITE)
        d.ellipse([95, 50, 165, 120], fill=WHITE)
        d.polygon([(40, 100), (160, 100), (100, 165)], fill=WHITE)
    return g


def sticker(kind, seed, size=250):
    s = size
    base = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([0, 0, s, s], 46, fill=WHITE)  # белая кромка стикера
    d.rounded_rectangle([14, 20, s - 14, s - 8], 36, fill=RED_D)
    d.rounded_rectangle([14, 14, s - 14, s - 18], 36, fill=RED)
    tex = paper_texture(s, s, (0, 0, 0), seed, strength=10).getchannel("R")
    shade = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    shade.putalpha(tex.point(lambda v: min(40, v)))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([14, 14, s - 14, s - 18], 36, fill=255)
    base.paste(Image.alpha_composite(base, shade), (0, 0), mask)
    g = icon_glyph(kind, int(s * 0.72))
    base.alpha_composite(g, ((s - g.width) // 2, (s - g.height) // 2 - 4))
    return with_shadow(base, off=(10, 14), blur=10, alpha=120)


def burst(size=110):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2
    pts = []
    for i in range(24):
        r = c if i % 2 == 0 else c * 0.5
        a = i * math.pi / 12
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=INK)
    return img


def folder(text_lines):
    w, h = 560, 640
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 40, w - 20, h - 10], 18, fill=(160, 160, 150))
    d.rounded_rectangle([20, 20, 220, 80], 14, fill=(160, 160, 150))
    for i in range(3):
        d.rectangle([40 + i * 6, 60 - i * 8, w - 40 - i * 6, h - 40], fill=(245, 243, 236))
    d.rounded_rectangle([10, 90, w - 30, h], 18, fill=(178, 178, 168))
    # скрепка
    d.rounded_rectangle([w - 120, 50, w - 80, 200], 20, outline=(110, 110, 110), width=7)
    for i, ln in enumerate(text_lines):
        d.text((w / 2 - 10, 330 + i * 92), ln, font=f_sans(78, 900), fill=INK, anchor="mm")
    return with_shadow(img, off=(14, 18), blur=14)


# ---------- лист ----------
STEPS = [
    # (время появления, kind, x, y, подпись, сторона текста)
    (2.6, "chat", 260, 980, ["Пишешь мне", "в Telegram"], "r"),
    (5.2, "video", 820, 1620, ["Брат показывает", "квартиру по видео"], "l"),
    (7.8, "doc", 260, 2260, ["Договор", "и предоплата"], "r"),
    (10.4, "key", 820, 2900, ["Встречаем", "и отдаём ключи"], "l"),
]
FOLDER_T, FOLDER_Y = 13.0, 3560
CTA_T, CTA_Y = 15.6, 4120
DUR = 19.0

CACHE = {}


def assets():
    if CACHE:
        return CACHE
    CACHE["bg"] = paper_texture(W, CH, BEIGE, 2, strength=9)
    CACHE["st"] = [sticker(k, 10 + i) for i, (_, k, *_r) in enumerate(STEPS)]
    CACHE["burst"] = burst()
    CACHE["folder"] = folder(["Квартира", "у Харама", "твоя"])
    CACHE["cta"] = sticker("heart", 30, size=200)
    # путь линии через центры стикеров с «рукописными» изгибами
    anchors = [(W / 2, 640)] + [(x, y) for _, _, x, y, *_ in STEPS] + [(W / 2, FOLDER_Y), (W / 2, CTA_Y - 120)]
    rng = np.random.default_rng(7)
    path = []
    for i in range(len(anchors) - 1):
        (x0, y0), (x1, y1) = anchors[i], anchors[i + 1]
        cx = (x0 + x1) / 2 + rng.uniform(-260, 260)
        cy = (y0 + y1) / 2 + rng.uniform(-80, 80)
        seg = []
        for k in range(60):
            s = k / 59
            x = (1 - s) ** 2 * x0 + 2 * (1 - s) * s * cx + s ** 2 * x1
            y = (1 - s) ** 2 * y0 + 2 * (1 - s) * s * cy + s ** 2 * y1
            x += 6 * math.sin(s * 14 + i)
            seg.append((x, y))
        path.append(seg)
    CACHE["path"] = path
    CACHE["seg_times"] = [(t - 1.4, t) for t, *_ in STEPS] + [(FOLDER_T - 1.4, FOLDER_T), (CTA_T - 1.2, CTA_T)]
    return CACHE


def camera_y(t):
    """Камера стоит, пока шаг появляется, и плавно едет к следующему перед его появлением."""
    keys = [(0.0, 0.0), (1.6, 0.0)]
    stops = [(tt, y - 1100) for tt, _, _, y, *_ in STEPS] + [(FOLDER_T, FOLDER_Y - 1050), (CTA_T, CH - H)]
    for tt, target in stops:
        keys += [(tt - 0.9, keys[-1][1]), (tt - 0.1, target)]
    keys.append((DUR, keys[-1][1]))
    for (t0, y0), (t1, y1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return y0 + (y1 - y0) * ease_out((t - t0) / max(1e-6, t1 - t0))
    return keys[-1][1]


def frame(t):
    A = assets()
    cy = int(clamp(camera_y(t), 0, CH - H))
    img = A["bg"].crop((0, cy, W, cy + H)).copy()
    d = ImageDraw.Draw(img)
    # заголовок
    a = ease_out(prog(t, 0.1, 0.5))
    if a > 0:
        for i, (ln, col) in enumerate([("Боишься снимать", INK), ("квартиру в Медине", RED), ("издалека?", INK)]):
            d.text((W / 2, 300 + i * 95 - cy + (1 - a) * 40), ln, font=f_sans(78, 900), fill=col + (int(255 * a),),
                   anchor="mm")
        b = ease_out(prog(t, 1.0, 0.5))
        d.text((W / 2, 600 - cy), "4 шага — и ключи у тебя", font=f_hand(64), fill=(60, 60, 60, int(255 * b)),
               anchor="mm")
    # линия от руки
    for seg, (t0, t1) in zip(A["path"], A["seg_times"]):
        p = prog(t, t0, t1 - t0)
        if p <= 0:
            continue
        n = max(2, int(len(seg) * p))
        pts = [(x, y - cy) for x, y in seg[:n]]
        d.line(pts, fill=INK, width=9, joint="curve")
    # шаги
    for i, (tt, kind, x, y, label, side) in enumerate(STEPS):
        p = prog(t, tt, 0.4)
        if p <= 0:
            continue
        st = A["st"][i]
        s = ease_back(p)
        sw = max(1, int(st.width * s))
        stc = st.resize((sw, sw), Image.BICUBIC).rotate((-5 if i % 2 else 5), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(stc, (int(x - stc.width / 2), int(y - cy - stc.height / 2)))
        if p < 1:
            bs = A["burst"]
            img.alpha_composite(bs, (int(x + 90), int(y - cy - 170)))
        q = ease_out(prog(t, tt + 0.25, 0.4))
        tx = x + 200 if side == "r" else x - 200
        anchor = "lm" if side == "r" else "rm"
        d.text((tx, y - cy - 80), f"{i + 1}", font=f_sans(56, 900), fill=RED + (int(255 * q),), anchor=anchor)
        for k, ln in enumerate(label):
            d.text((tx, y - cy - 10 + k * 62), ln, font=f_sans(48, 800), fill=INK + (int(255 * q),), anchor=anchor)
    # папка
    p = prog(t, FOLDER_T, 0.5)
    if p > 0:
        fo = A["folder"].rotate(-4 * (1 - ease_out(p)) - 2, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(fo, (int(W / 2 - fo.width / 2), int(FOLDER_Y - cy - fo.height / 2 + (1 - ease_out(p)) * 300)))
    # призыв
    p = prog(t, CTA_T, 0.4)
    if p > 0:
        pulse = 1 + 0.04 * math.sin((t - CTA_T) * 6) if p >= 1 else ease_back(p)
        bw, bh = 880 * pulse, 170 * pulse
        y = CTA_Y - cy
        d.rounded_rectangle([W / 2 - bw / 2 + 8, y - bh / 2 + 12, W / 2 + bw / 2 + 8, y + bh / 2 + 12], 40, fill=RED_D)
        d.rounded_rectangle([W / 2 - bw / 2, y - bh / 2, W / 2 + bw / 2, y + bh / 2], 40, fill=RED)
        d.text((W / 2, y - 22), "Хочешь квартиру?", font=f_sans(int(62 * pulse), 900), fill=WHITE, anchor="mm")
        d.text((W / 2, y + 42), "Напиши мне в Telegram", font=f_sans(int(44 * pulse), 700), fill=WHITE, anchor="mm")
    return img


def main():
    out = sys.argv[1]
    stills = sys.argv[2] if len(sys.argv) > 2 else None
    if stills:
        os.makedirs(stills, exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    shots = {int(x * FPS) for x in (1.8, 4.0, 6.6, 9.2, 11.8, 14.2, 18.0)}
    for i in range(int(DUR * FPS)):
        t = i / FPS
        rgb = frame(t).convert("RGB")
        proc.stdin.write(rgb.tobytes())
        if stills and i in shots:
            rgb.save(os.path.join(stills, f"{i:04d}.jpg"), quality=85)
    proc.stdin.close()
    proc.wait()


if __name__ == "__main__":
    main()
