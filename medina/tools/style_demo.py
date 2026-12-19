#!/usr/bin/env python3
"""Демо-ролик стилей монтажа (9:16) для серий про Медину.

Фон здесь синтетический: в реальном ролике вместо него будет кадр из Pexels
или съёмка брата. Запуск: python3 style_demo.py OUT.mp4 [STILLS_DIR]
"""
import math
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

GREEN = (14, 59, 46)
GREEN_D = (7, 32, 25)
GOLD = (212, 175, 55)
CREAM = (245, 239, 224)
RED = (214, 64, 64)
OK = (46, 170, 100)
WHITE = (255, 255, 255)


# ---------- утилиты ----------
@lru_cache(maxsize=None)
def font(size, weight=700, serif=False):
    if serif:
        f = ImageFont.truetype(os.path.join(FONTS, "PTSerif-Bold.ttf" if weight >= 600 else "PTSerif.ttf"), size)
        return f
    f = ImageFont.truetype(os.path.join(FONTS, "Montserrat.ttf"), size)
    f.set_variation_by_axes([weight])
    return f


@lru_cache(maxsize=None)
def arabic(size):
    return ImageFont.truetype(os.path.join(FONTS, "Amiri-Bold.ttf"), size, layout_engine=ImageFont.Layout.RAQM)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def prog(t, start, dur):
    return clamp((t - start) / dur)


def text_center(d, xy, s, f, fill=WHITE, stroke=0, stroke_fill=(0, 0, 0), anchor="mm"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def wrap(s, f, max_w):
    words, lines, cur = s.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.getlength(test) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def paste_alpha(base, layer, alpha):
    if alpha <= 0:
        return base
    if alpha >= 1:
        base.alpha_composite(layer)
        return base
    a = layer.getchannel("A").point(lambda v: int(v * alpha))
    layer = layer.copy()
    layer.putalpha(a)
    base.alpha_composite(layer)
    return base


# ---------- синтетический «кадр» (замена Pexels) ----------
@lru_cache(maxsize=None)
def footage(seed, top, bottom):
    rng = np.random.default_rng(seed)
    bw, bh = int(W * 1.25), int(H * 1.25)
    y = np.linspace(0, 1, bh)[:, None, None]
    grad = (np.array(top)[None, None, :] * (1 - y) + np.array(bottom)[None, None, :] * y)
    img = Image.fromarray(np.repeat(grad, bw, axis=1).astype(np.uint8), "RGB").convert("RGBA")
    glow = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for _ in range(26):
        r = rng.integers(40, 160)
        x, yy = rng.integers(0, bw), rng.integers(0, bh)
        c = (255, 214, 140, int(rng.integers(25, 70)))
        g.ellipse([x - r, yy - r, x + r, yy + r], fill=c)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    img.alpha_composite(glow)
    # силуэт города: простые блоки (без конкретных мечетей)
    sk = ImageDraw.Draw(img)
    base_y = int(bh * 0.80)
    x = 0
    while x < bw:
        w = int(rng.integers(60, 180))
        h = int(rng.integers(80, 320))
        sk.rectangle([x, base_y - h, x + w, bh], fill=(5, 20, 16, 235))
        x += w + int(rng.integers(0, 20))
    return img


def bg(t, seed=1, top=(32, 70, 60), bottom=(190, 130, 70), zoom=0.08, pan=(0.0, 0.0), dur=5.0, punch=0.0):
    src = footage(seed, top, bottom)
    bw, bh = src.size
    z = 1 + zoom * (t / dur) + punch
    cw, ch = bw / (1.25 * z), bh / (1.25 * z)
    cx = bw / 2 + pan[0] * (t / dur) * 80
    cy = bh / 2 + pan[1] * (t / dur) * 80
    box = (int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))
    frame = src.crop(box).resize((W, H), Image.BILINEAR)
    d = ImageDraw.Draw(frame)
    d.text((W - 30, H - 30), "[ кадр из Pexels ]", font=font(26, 500), fill=(255, 255, 255, 120), anchor="rb")
    return frame


def darken(img, a=0.35):
    ov = Image.new("RGBA", img.size, (0, 0, 0, int(255 * a)))
    img.alpha_composite(ov)
    return img


def style_tag(img, n, name):
    d = ImageDraw.Draw(img)
    s = f"СТИЛЬ {n} · {name}"
    f = font(30, 700)
    w = f.getlength(s) + 48
    d.rounded_rectangle([(W - w) / 2, 70, (W + w) / 2, 130], 30, fill=(0, 0, 0, 150))
    text_center(d, (W / 2, 100), s, f, fill=GOLD)


def logo(img):
    d = ImageDraw.Draw(img)
    d.ellipse([40, 160, 110, 230], fill=GREEN, outline=GOLD, width=4)
    text_center(d, (75, 195), "М", font(36, 800), fill=GOLD)


# ---------- стили ----------
def s_countdown(t):
    img = darken(bg(t, 3, (20, 40, 50), (150, 95, 60)), 0.45)
    d = ImageDraw.Draw(img)
    p = ease_back(prog(t, 0.1, 0.6))
    if p > 0:
        f = font(max(10, int(420 * p)), 900)
        text_center(d, (W / 2, 760), "50", f, fill=GOLD, stroke=8, stroke_fill=GREEN_D)
    a = ease_out(prog(t, 0.7, 0.4))
    if a > 0:
        text_center(d, (W / 2, 1010), "ДНЕЙ ДО РАМАДАНА", font(64, 800), fill=(255, 255, 255, int(255 * a)))
    b = ease_out(prog(t, 1.6, 0.5))
    if b > 0:
        y = 1250 + (1 - b) * 60
        for i, line in enumerate(wrap("Жильё у Харама дорожает каждую неделю", font(58, 700), 900)):
            text_center(d, (W / 2, y + i * 78), line, font(58, 700), fill=(255, 255, 255, int(255 * b)),
                        stroke=3, stroke_fill=(0, 0, 0))
    logo(img)
    style_tag(img, 1, "ОБРАТНЫЙ ОТСЧЁТ")
    return img


def s_dynamic(t):
    words = ["Как", "сказать", "«сколько", "стоит?»", "по-арабски?"]
    beat = 0.45
    idx = int(t / beat)
    punch = 0.06 * max(0, 1 - ((t % beat) / 0.15)) if t < len(words) * beat else 0
    img = darken(bg(t, 7, (60, 40, 30), (200, 150, 80), zoom=0.15, punch=punch), 0.35)
    d = ImageDraw.Draw(img)
    if t < len(words) * beat + 0.3:
        f = font(76, 900)
        line = " ".join(words[: min(idx + 1, len(words))])
        lines = wrap(line, f, 940)
        for li, ln in enumerate(lines):
            y = 1300 + li * 96
            x = (W - f.getlength(ln)) / 2
            for wi, w in enumerate(ln.split()):
                is_cur = w == words[min(idx, len(words) - 1)] and li == len(lines) - 1 and wi == len(ln.split()) - 1
                d.text((x, y), w, font=f, fill=GOLD if is_cur else WHITE, anchor="lm", stroke_width=6,
                       stroke_fill=(0, 0, 0))
                x += f.getlength(w + " ")
    else:
        p = ease_back(prog(t, len(words) * beat + 0.3, 0.5))
        text_center(d, (W / 2, 820), "بِكَم؟", arabic(max(10, int(230 * p))), fill=GOLD,
                    stroke=6, stroke_fill=GREEN_D)
        q = ease_out(prog(t, len(words) * beat + 0.7, 0.4))
        text_center(d, (W / 2, 1100), "«БИКАМ?»", font(110, 900), fill=(255, 255, 255, int(255 * q)),
                    stroke=6, stroke_fill=(0, 0, 0))
        text_center(d, (W / 2, 1240), "= Сколько стоит?", font(56, 600), fill=(255, 255, 255, int(255 * q)),
                    stroke=3, stroke_fill=(0, 0, 0))
    logo(img)
    style_tag(img, 2, "ДИНАМИЧНЫЙ")
    return img


def s_split(t):
    img = Image.new("RGBA", (W, H), GREEN_D)
    left = bg(t, 11, (60, 20, 20), (120, 50, 40))
    right = bg(t, 12, (15, 60, 40), (60, 140, 90))
    pl = ease_out(prog(t, 0.1, 0.5))
    pr = ease_out(prog(t, 0.9, 0.5))
    lw = W // 2
    img.alpha_composite(darken(left, 0.35).crop((0, 0, lw, H)), (int(-lw * (1 - pl)), 0))
    img.alpha_composite(darken(right, 0.35).crop((lw, 0, W, H)), (lw + int(lw * (1 - pr)), 0))
    d = ImageDraw.Draw(img)
    d.line([(lw, 0), (lw, H)], fill=GOLD, width=6)
    if pl > 0.5:
        d.ellipse([lw / 2 - 90, 620, lw / 2 + 90, 800], fill=RED)
        cx = lw / 2
        d.line([(cx - 40, 672), (cx + 40, 752)], fill=WHITE, width=18)
        d.line([(cx + 40, 672), (cx - 40, 752)], fill=WHITE, width=18)
        for i, ln in enumerate(["Платить", "всё сразу", "по фото"]):
            text_center(d, (lw / 2, 920 + i * 78), ln, font(58, 800), stroke=3)
    if pr > 0.5:
        d.ellipse([lw + lw / 2 - 90, 620, lw + lw / 2 + 90, 800], fill=OK)
        cx = lw + lw / 2
        d.line([(cx - 45, 712), (cx - 12, 748), (cx + 48, 672)], fill=WHITE, width=18, joint="curve")
        for i, ln in enumerate(["Видеозвонок", "из квартиры,", "потом", "предоплата"]):
            text_center(d, (lw + lw / 2, 920 + i * 78), ln, font(54, 800), stroke=3)
    a = ease_out(prog(t, 2.0, 0.5))
    if a > 0:
        text_center(d, (W / 2, 1480), "ОШИБКА  →  КАК ПРАВИЛЬНО", font(48, 800),
                    fill=GOLD + (int(255 * a),), stroke=3, stroke_fill=(0, 0, 0))
    style_tag(img, 3, "ОШИБКА / ПРАВИЛЬНО")
    return img


def bubble(d, x, y, w, text, f, mine, alpha=1.0):
    lines = wrap(text, f, w - 60)
    lh = f.size + 14
    h = len(lines) * lh + 40
    bx = x if not mine else W - x - w
    col = (255, 255, 255, int(255 * alpha)) if not mine else (220, 248, 198, int(255 * alpha))
    d.rounded_rectangle([bx, y, bx + w, y + h], 34, fill=col)
    for i, ln in enumerate(lines):
        d.text((bx + 30, y + 22 + i * lh), ln, font=f, fill=(20, 20, 20, int(255 * alpha)))
    return h


def s_chat(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    ys = np.linspace(0, 1, H)[:, None]
    grad = (np.array([150, 185, 140]) * (1 - ys) + np.array([110, 150, 120]) * ys)
    img.paste(Image.fromarray(np.repeat(grad[:, None, :], W, axis=1).astype(np.uint8)).convert("RGBA"))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 260], fill=(36, 47, 61))
    d.ellipse([60, 160, 140, 240], fill=GREEN, outline=GOLD, width=3)
    text_center(d, (100, 200), "М", font(40, 800), fill=GOLD)
    d.text((170, 178), "Медина · Квартиры", font=font(40, 700), fill=WHITE)
    d.text((170, 226), "онлайн", font=font(28, 500), fill=(140, 190, 230))
    f = font(42, 500)
    y = 360
    msgs = [
        (0.2, False, "Ас-саляму алейкум! Нужна квартира на Рамадан, нас 5 человек, двое детей."),
        (1.6, True, "Ва алейкум ас-салям! Есть 2 комнаты, 7 минут пешком до Харама."),
        (2.8, False, "А можно посмотреть квартиру до оплаты?"),
        (3.8, True, "Конечно. Брат покажет её по видеозвонку прямо сейчас."),
    ]
    for start, mine, txt in msgs:
        p = ease_out(prog(t, start, 0.35))
        if p <= 0:
            if mine and t > start - 0.8:
                dots = int(t * 4) % 4
                d.rounded_rectangle([W - 60 - 160, y, W - 60, y + 80], 34, fill=(220, 248, 198))
                text_center(d, (W - 140, y + 38), "•" * max(1, dots), font(50, 800), fill=(90, 90, 90))
            break
        h = bubble(d, 60, int(y + (1 - p) * 40), 760, txt, f, mine, p)
        y += h + 34
    style_tag(img, 4, "ЧАТ TELEGRAM")
    return img


def s_list(t):
    img = darken(bg(t, 21, (30, 50, 45), (170, 140, 90), zoom=0.05), 0.55)
    d = ImageDraw.Draw(img)
    text_center(d, (W / 2, 330), "5 ВЕЩЕЙ, БЕЗ КОТОРЫХ", font(58, 900), fill=WHITE, stroke=3)
    text_center(d, (W / 2, 410), "НЕ ЕДЬ В МЕДИНУ", font(58, 900), fill=GOLD, stroke=3)
    items = ["Приложение Nusuk", "Сим-карта с интернетом", "Удобная обувь", "Наличные риалы", "Договор на жильё"]
    for i, it in enumerate(items):
        p = ease_out(prog(t, 0.5 + i * 0.75, 0.4))
        if p <= 0:
            continue
        y = 620 + i * 200
        x = 110 + (1 - p) * 300
        d.rounded_rectangle([x, y, x + 860, y + 150], 30, fill=(255, 255, 255, int(235 * p)))
        d.ellipse([x + 25, y + 25, x + 125, y + 125], fill=GREEN)
        text_center(d, (x + 75, y + 75), str(i + 1), font(60, 900), fill=GOLD)
        d.text((x + 160, y + 75), it, font=font(48, 700), fill=(20, 30, 25, int(255 * p)), anchor="lm")
    # полоса прогресса
    d.rectangle([0, 0, W, 14], fill=(0, 0, 0, 120))
    d.rectangle([0, 0, int(W * clamp(t / 5.0)), 14], fill=GOLD)
    style_tag(img, 5, "СПИСОК")
    return img


def s_map(t):
    img = Image.new("RGBA", (W, H), (233, 227, 210, 255))
    d = ImageDraw.Draw(img)
    # стилизованные кварталы
    rng = np.random.default_rng(5)
    for gx in range(0, W, 180):
        for gy in range(300, H - 300, 180):
            d.rounded_rectangle([gx + 18, gy + 18, gx + 162, gy + 162], 16,
                                fill=(214, 206, 186) if rng.random() > 0.2 else (196, 215, 180))
    route = [(180, 1460), (180, 1180), (540, 1180), (540, 900), (900, 900), (900, 620)]
    seg = [math.dist(route[i], route[i + 1]) for i in range(len(route) - 1)]
    total = sum(seg)
    p = ease_out(prog(t, 0.6, 3.0)) * total
    pts, acc = [route[0]], 0
    for i, L in enumerate(seg):
        if acc + L <= p:
            pts.append(route[i + 1])
            acc += L
        else:
            r = (p - acc) / L
            a, b = route[i], route[i + 1]
            pts.append((a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r))
            break
    d.line(route, fill=(255, 255, 255), width=34, joint="curve")
    if len(pts) > 1:
        d.line(pts, fill=GREEN, width=22, joint="curve")
    hx, hy = pts[-1]
    d.ellipse([hx - 26, hy - 26, hx + 26, hy + 26], fill=GOLD, outline=GREEN_D, width=6)
    # точки
    d.ellipse([140, 1420, 220, 1500], fill=WHITE, outline=GREEN, width=8)
    d.rounded_rectangle([60, 1520, 300, 1590], 20, fill=GREEN)
    text_center(d, (180, 1555), "КВАРТИРА", font(34, 800), fill=WHITE)
    d.ellipse([860, 580, 940, 660], fill=GOLD, outline=GREEN_D, width=8)
    d.rounded_rectangle([780, 480, 1020, 550], 20, fill=GOLD)
    text_center(d, (900, 515), "ХАРАМ", font(36, 900), fill=GREEN_D)
    # счётчики
    secs = int(432 * clamp(p / total))
    d.rounded_rectangle([60, 1680, W - 60, 1840], 36, fill=GREEN)
    text_center(d, (W * 0.3, 1735), f"{secs // 60:02d}:{secs % 60:02d}", font(78, 900), fill=GOLD)
    text_center(d, (W * 0.3, 1800), "пешком", font(32, 600), fill=CREAM)
    text_center(d, (W * 0.72, 1735), f"{int(550 * clamp(p / total))} м", font(78, 900), fill=GOLD)
    text_center(d, (W * 0.72, 1800), "расстояние", font(32, 600), fill=CREAM)
    style_tag(img, 6, "КАРТА И СЧЁТЧИК")
    return img


def s_docu(t):
    img = bg(t, 31, (70, 80, 90), (220, 190, 140), zoom=0.12, pan=(0.6, -0.3))
    # лёгкая «плёночная» виньетка
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-300, -200, W + 300, H + 200], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 200))
    dark.putalpha(vig.point(lambda v: 200 - int(v * 200 / 255)))
    img.alpha_composite(dark)
    # затемнение снизу под титр
    ys = np.linspace(0, 1, 800)[:, None]
    shade = Image.fromarray((np.repeat(ys, W, axis=1) * 230).astype(np.uint8), "L")
    low = Image.new("RGBA", (W, 800), (0, 0, 0, 255))
    low.putalpha(shade)
    img.alpha_composite(low, (0, H - 800))
    d = ImageDraw.Draw(img)
    a = ease_out(prog(t, 0.8, 1.0))
    if a > 0:
        d.rectangle([90, 1360, 96, 1560], fill=GOLD + (int(255 * a),))
        d.text((130, 1400), "Мечеть Куба", font=font(86, 700, serif=True), fill=(255, 255, 255, int(255 * a)),
               anchor="lm")
        d.text((130, 1490), "Первая мечеть в истории ислама", font=font(44, 400, serif=True),
               fill=(240, 230, 210, int(255 * a)), anchor="lm")
        d.text((130, 1550), "≈5 км от Мечети Пророка", font=font(38, 400, serif=True),
               fill=(220, 200, 160, int(255 * a)), anchor="lm")
    style_tag(img, 7, "ДОКУМЕНТАЛЬНЫЙ")
    return img


def s_cinema(t):
    img = bg(t, 41, (10, 20, 40), (90, 70, 90), zoom=0.04, dur=4.0)
    d = ImageDraw.Draw(img)
    bar = 330
    d.rectangle([0, 0, W, bar], fill=(0, 0, 0))
    d.rectangle([0, H - bar, W, H], fill=(0, 0, 0))
    a = math.sin(math.pi * clamp((t - 0.5) / 3.0))
    if a > 0:
        text_center(d, (W / 2, H / 2 + 300), "Медина. За час до фаджра.", font(54, 400, serif=True),
                    fill=(255, 255, 255, int(255 * a)))
    style_tag(img, 8, "КИНЕМАТОГРАФИЧНЫЙ")
    return img


def s_end(t):
    img = Image.new("RGBA", (W, H), GREEN + (255,))
    d = ImageDraw.Draw(img)
    p = ease_back(prog(t, 0.1, 0.5))
    r = int(130 * p)
    if r > 0:
        d.ellipse([W / 2 - r, 620 - r, W / 2 + r, 620 + r], fill=GREEN_D, outline=GOLD, width=8)
        text_center(d, (W / 2, 620), "М", font(max(10, int(150 * p)), 800), fill=GOLD)
    a = ease_out(prog(t, 0.5, 0.4))
    text_center(d, (W / 2, 900), "Квартиры у Харама", font(66, 800), fill=(255, 255, 255, int(255 * a)))
    text_center(d, (W / 2, 980), "на Рамадан", font(66, 800), fill=(255, 255, 255, int(255 * a)))
    b = ease_out(prog(t, 0.9, 0.4))
    if b > 0:
        pulse = 1 + 0.04 * math.sin(t * 6)
        bw, bh = 760 * pulse, 150 * pulse
        d.rounded_rectangle([W / 2 - bw / 2, 1200 - bh / 2, W / 2 + bw / 2, 1200 + bh / 2], 75, fill=GOLD)
        text_center(d, (W / 2, 1200), "ПИШИ В TELEGRAM  →", font(54, 900), fill=GREEN_D)
        text_center(d, (W / 2, 1340), "@название_канала", font(48, 600), fill=CREAM)
    style_tag(img, 9, "ФИНАЛЬНЫЙ ЭКРАН")
    return img


STYLES = [
    (s_countdown, 4.0), (s_dynamic, 4.5), (s_split, 4.0), (s_chat, 5.0), (s_list, 5.0),
    (s_map, 4.5), (s_docu, 4.0), (s_cinema, 4.0), (s_end, 3.0),
]


def main():
    out = sys.argv[1]
    stills = sys.argv[2] if len(sys.argv) > 2 else None
    if stills:
        os.makedirs(stills, exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    for si, (fn, dur) in enumerate(STYLES):
        n = int(dur * FPS)
        for i in range(n):
            t = i / FPS
            frame = fn(t).convert("RGB")
            # короткий переход-вспышка между стилями
            if i < 4 and si > 0:
                frame = Image.blend(frame, Image.new("RGB", (W, H), (255, 255, 255)), 0.5 * (1 - i / 4))
            proc.stdin.write(frame.tobytes())
            if stills and i == int(n * 0.8):
                frame.save(os.path.join(stills, f"{si + 1:02d}.jpg"), quality=85)
    proc.stdin.close()
    proc.wait()


if __name__ == "__main__":
    main()
