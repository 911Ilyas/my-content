#!/usr/bin/env python3
"""Демо стиля «бумажный коллаж» (стоп-моушен, 9:16).

Рваная бумага, полароид со скотчем, записки от руки, маркерная стрелка,
печать. В реальном ролике в полароид ставится настоящее фото брата.
Запуск: python3 collage_demo.py OUT.mp4 [STILL.jpg]
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_demo import W, H, FONTS, footage, ease_back, ease_out, prog, clamp  # noqa: E402

FPS = 30
STOP = 12  # кадров в секунду «стоп-моушен»
DUR = 7.0

INK = (28, 26, 24)
RED = (200, 38, 38)


def f_sans(size, w=800):
    f = ImageFont.truetype(os.path.join(FONTS, "Montserrat.ttf"), size)
    f.set_variation_by_axes([w])
    return f


def f_hand(size, w=700):
    f = ImageFont.truetype(os.path.join(FONTS, "Caveat.ttf"), size)
    f.set_variation_by_axes([w])
    return f


def f_stamp(size):
    return ImageFont.truetype(os.path.join(FONTS, "RubikMonoOne.ttf"), size)


# ---------- бумага ----------
def paper_texture(w, h, color, seed, strength=14):
    rng = np.random.default_rng(seed)
    base = np.ones((h, w, 3)) * np.array(color)
    noise = rng.normal(0, strength, (h // 4 + 1, w // 4 + 1))
    noise = np.array(Image.fromarray(noise.astype(np.float32)).resize((w, h), Image.BICUBIC))
    fine = rng.normal(0, strength * 0.4, (h, w))
    base += (noise + fine)[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # волокна
    d = ImageDraw.Draw(img)
    for _ in range(int(w * h / 9000)):
        x, y = rng.integers(0, w), rng.integers(0, h)
        L = rng.integers(6, 22)
        a = rng.uniform(0, math.pi)
        c = tuple(int(v * rng.uniform(0.85, 1.08)) for v in color) + (90,)
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=c, width=1)
    return img


def torn_mask(w, h, seed, rough=10, sides="tblr"):
    rng = np.random.default_rng(seed)
    pts = []
    step = 14

    def j(on):
        return rng.uniform(-rough, rough) if on else 0

    for x in range(0, w + 1, step):
        pts.append((x, rough + j("t" in sides)))
    for y in range(0, h + 1, step):
        pts.append((w - rough + j("r" in sides), y))
    for x in range(w, -1, -step):
        pts.append((x, h - rough + j("b" in sides)))
    for y in range(h, -1, -step):
        pts.append((rough + j("l" in sides), y))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def torn_piece(w, h, color, seed, rough=10, sides="tblr"):
    """Кусок рваной бумаги с белой кромкой разрыва."""
    pad = 6
    tex = paper_texture(w, h, color, seed)
    outer = torn_mask(w, h, seed, rough, sides)
    inner = outer.filter(ImageFilter.MinFilter(2 * pad + 1)) if rough else outer
    edge = Image.new("RGBA", (w, h), (250, 246, 236, 255))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(edge, (0, 0), outer)
    out.paste(tex, (0, 0), inner)
    return out


def with_shadow(piece, off=(10, 14), blur=12, alpha=110):
    w, h = piece.size
    m = 40
    canvas = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, alpha))
    sh.putalpha(piece.getchannel("A").point(lambda v: v * alpha // 255))
    canvas.alpha_composite(sh, (m + off[0], m + off[1]))
    canvas = canvas.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(piece, (m, m))
    return canvas


def strip(text, color, seed, font, fill=INK, padx=50, pady=34):
    tw = font.getlength(text)
    bb = font.getbbox(text)
    w, h = int(tw + 2 * padx), int(bb[3] - bb[1] + 2 * pady)
    p = torn_piece(w, h, color, seed, rough=9)
    d = ImageDraw.Draw(p)
    d.text((w / 2, h / 2), text, font=font, fill=fill, anchor="mm")
    return with_shadow(p)


def note(lines, color, seed, font, w=560, fill=INK, clip=False):
    lh = font.size * 1.05
    h = int(len(lines) * lh + 90)
    p = torn_piece(w, h, color, seed, rough=6, sides="b")
    d = ImageDraw.Draw(p)
    # линейки как в тетради
    for i in range(len(lines)):
        y = 45 + (i + 1) * lh - 2
        d.line([(20, y), (w - 20, y)], fill=(120, 150, 200, 70), width=2)
    for i, ln in enumerate(lines):
        d.text((40, 45 + i * lh), ln, font=font, fill=fill)
    out = with_shadow(p)
    if clip:
        d2 = ImageDraw.Draw(out)
        x = out.width - 140
        d2.rounded_rectangle([x, 10, x + 44, 130], 22, outline=(150, 155, 160), width=7)
        d2.rounded_rectangle([x + 10, 30, x + 34, 110], 12, outline=(175, 180, 185), width=5)
    return out


def polaroid(seed, caption):
    pw, ph = 620, 720
    card = paper_texture(pw, ph, (250, 248, 242), seed, strength=5)
    photo = footage(seed, (40, 70, 80), (215, 160, 95)).resize((540, 560 * 1300 // 1350)).crop((0, 0, 540, 540))
    card.paste(photo, (40, 40))
    d = ImageDraw.Draw(card)
    d.text((pw / 2, 640), caption, font=f_hand(56), fill=(40, 50, 90), anchor="mm")
    d.text((pw - 50, 560), "[ фото брата ]", font=f_sans(20, 500), fill=(255, 255, 255, 170), anchor="rb")
    out = with_shadow(card, off=(14, 20), blur=16)
    # скотч
    tape = Image.new("RGBA", (200, 64), (240, 232, 200, 150))
    tape.putalpha(torn_mask(200, 64, seed + 9, rough=5, sides="lr").point(lambda v: v * 150 // 255))
    tape = tape.rotate(-28, expand=True, resample=Image.BICUBIC)
    out.alpha_composite(tape, (out.width - 200, 0))
    return out


def stamp(text):
    f = f_stamp(120)
    tw = int(f.getlength(text)) + 80
    img = Image.new("RGBA", (tw, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, tw - 8, 212], 24, outline=RED, width=14)
    d.text((tw / 2, 112), text, font=f, fill=RED, anchor="mm")
    rng = np.random.default_rng(3)
    grunge = (rng.random((220, tw)) > 0.22).astype(np.uint8) * 255
    grunge = Image.fromarray(grunge, "L").filter(ImageFilter.GaussianBlur(0.8))
    a = Image.fromarray(np.minimum(np.array(img.getchannel("A")), np.array(grunge)))
    img.putalpha(a.point(lambda v: int(v * 0.9)))
    return img


# ---------- сцена ----------
BG = None


def background():
    global BG
    if BG is None:
        BG = paper_texture(W, H, (176, 140, 98), 1, strength=18)
        vig = Image.new("L", (W, H), 0)
        ImageDraw.Draw(vig).ellipse([-250, -200, W + 250, H + 200], fill=255)
        vig = vig.filter(ImageFilter.GaussianBlur(180))
        dark = Image.new("RGBA", (W, H), (40, 25, 10, 255))
        dark.putalpha(vig.point(lambda v: 150 - int(v * 150 / 255)))
        BG.alpha_composite(dark)
    return BG.copy()


EL = {}


def elements():
    if EL:
        return EL
    EL["t1"] = strip("КАК МЕНЯ ЧУТЬ", (246, 240, 226), 11, f_sans(70, 900))
    EL["t2"] = strip("НЕ ОБМАНУЛИ В МЕДИНЕ", (244, 205, 60), 12, f_sans(62, 900))
    EL["pol"] = polaroid(5, "«5 минут до Харама»")
    EL["n1"] = note(["Обещали:", "5 минут пешком"], (250, 250, 245), 21, f_hand(70), w=520, clip=True)
    EL["n2"] = note(["На деле:", "25 минут на такси"], (255, 236, 150), 22, f_hand(70), w=560)
    EL["st"] = stamp("ОБМАН")
    EL["b1"] = strip("Как проверить квартиру?", (246, 240, 226), 31, f_sans(52, 800))
    EL["b2"] = strip("3 шага — в этом видео ↓", (60, 110, 80), 32, f_sans(50, 800), fill=(255, 255, 255))
    return EL


def place(canvas, img, cx, cy, rot, scale, t_unique, key, alpha=1.0):
    rng = np.random.default_rng(abs(hash((key, t_unique))) % (2 ** 32))
    jx, jy, jr = rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), rng.uniform(-0.5, 0.5)
    if scale != 1:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BICUBIC)
    img = img.rotate(rot + jr, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(img, (int(cx - img.width / 2 + jx), int(cy - img.height / 2 + jy)))


def pop(t, start, d=0.35):
    """Стоп-моушен «прыжок» на место: масштаб 1.15 → 1."""
    p = prog(t, start, d)
    return p > 0, 1 + 0.15 * (1 - ease_out(p))


def marker_arrow(canvas, t, start, a, b, ctrl, d=0.6):
    p = ease_out(prog(t, start, d))
    if p <= 0:
        return
    dr = ImageDraw.Draw(canvas)
    pts = []
    n = 40
    for i in range(int(n * p) + 1):
        s = i / n
        x = (1 - s) ** 2 * a[0] + 2 * (1 - s) * s * ctrl[0] + s ** 2 * b[0]
        y = (1 - s) ** 2 * a[1] + 2 * (1 - s) * s * ctrl[1] + s ** 2 * b[1]
        pts.append((x, y))
    if len(pts) > 1:
        dr.line(pts, fill=RED + (235,), width=16, joint="curve")
    if p >= 1:
        x1, y1 = pts[-2]
        x2, y2 = pts[-1]
        ang = math.atan2(y2 - y1, x2 - x1)
        for da in (2.5, -2.5):
            dr.line([(x2, y2), (x2 + 60 * math.cos(ang + da), y2 + 60 * math.sin(ang + da))], fill=RED, width=16)


def scribble_underline(canvas, t, start, x0, x1, y, d=0.4):
    p = ease_out(prog(t, start, d))
    if p <= 0:
        return
    dr = ImageDraw.Draw(canvas)
    xs = np.linspace(x0, x0 + (x1 - x0) * p, 30)
    pts = [(x, y + 6 * math.sin(x / 30)) for x in xs]
    dr.line(pts, fill=RED, width=10, joint="curve")


def frame(t):
    E = elements()
    tu = int(t * STOP)  # «уникальный» кадр стоп-моушена
    c = background()
    vis, s = pop(t, 0.0)
    if vis:
        place(c, E["t1"], W / 2 - 40, 250, -3, s, tu, "t1")
    vis, s = pop(t, 0.35)
    if vis:
        place(c, E["t2"], W / 2 + 30, 370, 2, s, tu, "t2")
    p = prog(t, 0.9, 0.45)
    if p > 0:
        y = 860 + (1 - ease_out(p)) * 900
        place(c, E["pol"], 360, y, -6, 1, tu, "pol")
    vis, s = pop(t, 1.8)
    if vis:
        place(c, E["n1"], 790, 700, 5, s, tu, "n1")
    marker_arrow(c, t, 2.6, (800, 880), (760, 1210), (930, 1050))
    vis, s = pop(t, 3.1)
    if vis:
        place(c, E["n2"], 720, 1340, -3, s, tu, "n2")
    p = prog(t, 3.9, 0.25)
    if p > 0:
        sc = 1.6 - 0.6 * ease_out(p)
        shake = (1 - p) * 10
        place(c, E["st"], 520 + shake, 1030, -14, sc, tu, "st", alpha=min(1, p * 2))
    vis, s = pop(t, 4.8)
    if vis:
        place(c, E["b1"], W / 2, 1640, -1.5, s, tu, "b1")
    vis, s = pop(t, 5.3)
    if vis:
        place(c, E["b2"], W / 2 + 20, 1760, 1.5, s, tu, "b2")
    return c


def main():
    out = sys.argv[1]
    still = sys.argv[2] if len(sys.argv) > 2 else None
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    last_u, last = None, None
    for i in range(int(DUR * FPS)):
        t = i / FPS
        u = int(t * STOP)
        if u != last_u:  # рендерим только новые кадры стоп-моушена
            last = frame(u / STOP).convert("RGB").tobytes()
            last_u = u
        proc.stdin.write(last)
    proc.stdin.close()
    proc.wait()
    if still:
        frame(6.5).convert("RGB").save(still, quality=88)


if __name__ == "__main__":
    main()
