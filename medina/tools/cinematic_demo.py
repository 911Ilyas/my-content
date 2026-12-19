#!/usr/bin/env python3
"""Шаблон A: «кинематографичный документальный» (демо, 9:16).

Тёмная гамма, обесцвеченный кадр, кинетическая типографика (белое + серое),
крупная цифра с зерном, изометрическая карта, карточка-документ, мокап телефона.
Фон синтетический: в реальном ролике кадры из Pexels / от брата.
Запуск: python3 cinematic_demo.py OUT.mp4 [STILLS_DIR]
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_demo import W, H, FONTS, footage, ease_out, ease_back, prog, clamp  # noqa: E402

FPS = 30
BLACK = (9, 13, 12)
TEAL = (70, 190, 155)
GREY = (150, 156, 154)
WHITE = (240, 242, 240)
PAPER = (238, 234, 225)


def fnt(size, w=700):
    f = ImageFont.truetype(os.path.join(FONTS, "Montserrat.ttf"), size)
    f.set_variation_by_axes([w])
    return f


def serif(size):
    return ImageFont.truetype(os.path.join(FONTS, "PTSerif.ttf"), size)


RNG = np.random.default_rng(0)
GRAIN = [Image.fromarray(RNG.normal(128, 40, (H // 2, W // 2)).clip(0, 255).astype(np.uint8), "L").resize((W, H))
         for _ in range(6)]


GRAIN_F = [(np.array(g).astype(np.int16) - 128) for g in GRAIN]


def grain(img, t, amount=0.22):
    a = np.array(img.convert("RGB")).astype(np.int16)
    a += (GRAIN_F[int(t * 24) % len(GRAIN_F)] * amount).astype(np.int16)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def graded_footage(t, seed, dur, zoom=0.10):
    src = footage(seed, (40, 60, 70), (150, 120, 90))
    bw, bh = src.size
    z = 1 + zoom * (t / dur)
    cw, ch = bw / (1.25 * z), bh / (1.25 * z)
    box = (int(bw / 2 - cw / 2), int(bh / 2 - ch / 2), int(bw / 2 + cw / 2), int(bh / 2 + ch / 2))
    fr = src.crop(box).resize((W, H), Image.BILINEAR).convert("RGB")
    fr = ImageOps.grayscale(fr).convert("RGB")
    fr = Image.blend(fr, Image.new("RGB", (W, H), (20, 45, 40)), 0.35)
    out = fr.convert("RGBA")
    # затемнение снизу и сверху
    ys = np.linspace(0, 1, H)
    a = (np.clip((ys - 0.35) / 0.65, 0, 1) ** 1.4 * 235 + np.clip((0.15 - ys) / 0.15, 0, 1) * 120).astype(np.uint8)
    shade = Image.fromarray(np.repeat(a[:, None], W, axis=1), "L")
    blk = Image.new("RGBA", (W, H), BLACK + (255,))
    blk.putalpha(shade)
    out.alpha_composite(blk)
    ImageDraw.Draw(out).text((W - 30, 40), "[ кадр из Pexels ]", font=fnt(24, 500), fill=(255, 255, 255, 110),
                             anchor="rt")
    return out


def kinetic(img, t, start, lines, x=80, y=1250, size=76, gap=1.12, per_word=0.12):
    """lines: [[(word, 'w'|'g'), ...], ...]  w = белое жирное, g = серое лёгкое."""
    d = ImageDraw.Draw(img)
    k = 0
    for li, words in enumerate(lines):
        cx = x
        for word, kind in words:
            p = ease_out(prog(t, start + k * per_word, 0.35))
            k += 1
            f = fnt(size, 800 if kind == "w" else 400)
            if p > 0:
                col = (WHITE if kind == "w" else GREY) + (int(255 * p),)
                d.text((cx, y + li * size * gap + (1 - p) * 30), word, font=f, fill=col)
            cx += f.getlength(word + " ")


def big_number(t, start, text):
    img = Image.new("RGBA", (W, H), BLACK + (255,))
    p = ease_out(prog(t, start, 0.8))
    f = fnt(460, 800)
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).text((W / 2, 820), text, font=f, fill=255, anchor="mm")
    # «зернистая» цифра: маска × шум, проявляется со временем
    noise = np.array(GRAIN[int(t * 24) % 6]).astype(np.float32) / 255
    thr = 1.0 - p
    dots = (noise > thr * 0.9).astype(np.float32)
    arr = np.array(m).astype(np.float32) / 255 * (0.55 + 0.45 * dots)
    glow = Image.fromarray((arr * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (W, H), TEAL).split(),
                                             glow.point(lambda v: v // 2))))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (W, H), WHITE).split(),
                                             Image.fromarray((arr * 255 * p).astype(np.uint8)))))
    return img


# ---------- изометрическая карта ----------
ISO = {}


def iso_map():
    if "img" in ISO:
        return ISO
    MW, MH = 1600, 1400
    img = Image.new("RGBA", (MW, MH), BLACK + (255,))
    d = ImageDraw.Draw(img)
    tw, th = 120, 60
    ox, oy = MW / 2, 220
    rng = np.random.default_rng(4)
    N = 11

    def iso(gx, gy, z=0):
        return ox + (gx - gy) * tw / 2, oy + (gx + gy) * th / 2 - z

    # тонкая сетка-рельеф
    for i in range(-2, N + 3):
        d.line([iso(i, -2), iso(i, N + 2)], fill=(30, 42, 40), width=1)
        d.line([iso(-2, i), iso(N + 2, i)], fill=(30, 42, 40), width=1)
    street = lambda v: v % 3 == 0  # noqa: E731
    cells = [(gx, gy) for gx in range(N) for gy in range(N) if not (street(gx) or street(gy))]
    cells.sort(key=lambda c: c[0] + c[1])
    for gx, gy in cells:
        hgt = int(rng.integers(20, 110))
        if (gx, gy) in [(7, 1), (8, 1), (7, 2), (8, 2)]:
            continue  # площадь Харама
        inset = 0.12
        a, b, c, e = (gx + inset, gy + inset), (gx + 1 - inset, gy + inset), (gx + 1 - inset, gy + 1 - inset), (
            gx + inset, gy + 1 - inset)
        top = [iso(*a, hgt), iso(*b, hgt), iso(*c, hgt), iso(*e, hgt)]
        left = [iso(*e, hgt), iso(*c, hgt), iso(*c, 0), iso(*e, 0)]
        right = [iso(*b, hgt), iso(*c, hgt), iso(*c, 0), iso(*b, 0)]
        d.polygon(left, fill=(26, 34, 33))
        d.polygon(right, fill=(38, 48, 46))
        d.polygon(top, fill=(62, 74, 71))
        # «окна»
        for k in range(8, hgt - 6, 16):
            p1 = iso(c[0], c[1] - 0.6, k)
            d.line([p1, iso(c[0], c[1] - 0.25, k)], fill=(120, 110, 70), width=2)
    # Харам: светлая площадь и минареты
    plaza = [iso(7, 1), iso(9, 1), iso(9, 3), iso(7, 3)]
    d.polygon(plaza, fill=(205, 205, 195))
    for mx, my in [(7.1, 1.1), (8.9, 1.1), (8.9, 2.9), (7.1, 2.9)]:
        bx, by = iso(mx, my)
        d.rectangle([bx - 5, by - 120, bx + 5, by], fill=(230, 230, 222))
        d.polygon([(bx - 8, by - 120), (bx + 8, by - 120), (bx, by - 145)], fill=(230, 230, 222))
    route = [(1.5, 9.5), (3, 9.5), (3, 6), (6, 6), (6, 3), (7, 3)]
    ISO.update(img=img, route=[iso(x, y) for x, y in route], A=iso(1.5, 9.5), B=iso(8, 2))
    return ISO


def map_scene(t, start, dur):
    M = iso_map()
    lt = t - start
    src = M["img"]
    z = 1.0 + 0.12 * (lt / dur)
    cw, ch = src.width / z, src.width / z * H / W
    cx, cy = src.width / 2, src.height / 2 + 60
    crop = src.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H))
    img = crop.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    sx = W / cw
    tr = lambda p: ((p[0] - (cx - cw / 2)) * sx, (p[1] - (cy - ch / 2)) * sx)  # noqa: E731
    pts = [tr(p) for p in M["route"]]
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg)
    pr = ease_out(prog(t, start + 0.4, 2.0)) * total
    drawn, acc = [pts[0]], 0
    for i, L in enumerate(seg):
        if acc + L <= pr:
            drawn.append(pts[i + 1])
            acc += L
        else:
            r = (pr - acc) / L
            drawn.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r))
            break
    if len(drawn) > 1:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).line(drawn, fill=TEAL + (200,), width=26, joint="curve")
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
        d.line(drawn, fill=(170, 255, 225), width=8, joint="curve")
    a = tr(M["A"])
    b = tr(M["B"])
    d.ellipse([a[0] - 16, a[1] - 16, a[0] + 16, a[1] + 16], fill=TEAL)
    d.text((a[0], a[1] - 40), "Квартира", font=fnt(34, 700), fill=WHITE, anchor="mb")
    d.text((b[0], b[1] - 170), "Мечеть Пророка ﷺ".replace(" ﷺ", ""), font=fnt(34, 700), fill=WHITE, anchor="mb")
    d.text((70, 300), "medina  /  route map", font=fnt(26, 500), fill=GREY)
    if pr >= total * 0.99:
        q = ease_out(prog(t, start + 2.4, 0.4))
        d.rounded_rectangle([a[0] + 30, a[1] - 150, a[0] + 330, a[1] - 60], 20, fill=(15, 25, 23, int(230 * q)),
                            outline=TEAL + (int(255 * q),), width=3)
        d.text((a[0] + 180, a[1] - 105), "7 мин пешком", font=fnt(36, 800), fill=WHITE + (int(255 * q),),
               anchor="mm")
    return img


# ---------- карточка-документ ----------
def doc_card(t, start):
    w, h = 820, 900
    card = Image.new("RGBA", (w, h), PAPER + (255,))
    d = ImageDraw.Draw(card)
    d.rectangle([40, 40, 70, 70], fill=(30, 30, 30))
    d.text((90, 55), "АРЕНДА · МЕДИНА", font=fnt(24, 700), fill=(40, 40, 40), anchor="lm")
    d.text((w - 40, 55), "РАМАДАН 2027", font=fnt(24, 600), fill=(90, 90, 90), anchor="rm")
    d.text((w / 2, 150), "Сведения о квартире", font=serif(60), fill=(25, 25, 25), anchor="mm")
    rows = [("Район", "Центральный"), ("До Харама", "7 минут пешком"), ("Комнаты", "2 спальни, кухня"),
            ("Гостей", "до 6 человек"), ("Проверено", "по видеосвязи")]
    for i, (k, v) in enumerate(rows):
        y = 250 + i * 88
        d.line([(40, y + 60), (w - 40, y + 60)], fill=(205, 200, 190), width=2)
        d.text((40, y + 25), k, font=fnt(30, 500), fill=(110, 110, 110), anchor="lm")
        d.text((w - 40, y + 25), v, font=fnt(32, 700), fill=(25, 25, 25), anchor="rm")
    p = ease_back(prog(t, start + 1.3, 0.35))
    if p > 0:
        st = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([5, 5, 415, 115], 16, outline=(30, 140, 100), width=8)
        sd.text((210, 60), "СВОБОДНО", font=fnt(56, 900), fill=(30, 140, 100), anchor="mm")
        st = st.rotate(-8, expand=True, resample=Image.BICUBIC)
        s = 1.4 - 0.4 * p
        st = st.resize((int(st.width * s), int(st.height * s)))
        card.alpha_composite(st, ((w - st.width) // 2, h - st.height - 15))
    q = ease_out(prog(t, start, 0.6))
    card = card.rotate(-3 + 3 * (1 - q), expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
    sh.putalpha(card.getchannel("A").point(lambda v: v // 2))
    return card, sh, q


# ---------- мокап телефона ----------
def phone(t, start):
    pw, ph = 620, 1240
    ph_img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph_img)
    d.rounded_rectangle([0, 0, pw, ph], 90, fill=(25, 25, 28))
    d.rounded_rectangle([14, 14, pw - 14, ph - 14], 78, fill=(17, 23, 30))
    d.rounded_rectangle([pw / 2 - 90, 34, pw / 2 + 90, 82], 24, fill=(0, 0, 0))
    d.text((60, 58), "16:07", font=fnt(26, 700), fill=WHITE, anchor="lm")
    d.ellipse([pw / 2 - 90, 150, pw / 2 + 90, 330], fill=(20, 60, 50), outline=TEAL, width=5)
    d.text((pw / 2, 240), "М", font=fnt(90, 800), fill=TEAL, anchor="mm")
    d.text((pw / 2, 380), "Медина · Квартиры", font=fnt(40, 800), fill=WHITE, anchor="mm")
    d.text((pw / 2, 428), "Telegram-канал", font=fnt(26, 500), fill=GREY, anchor="mm")
    d.text((pw / 2, 500), "Квартиры у Харама на Рамадан.", font=fnt(26, 500), fill=WHITE, anchor="mm")
    d.text((pw / 2, 538), "Проверяем лично. Встречаем.", font=fnt(26, 500), fill=WHITE, anchor="mm")
    q = 1 + 0.05 * math.sin((t - start) * 6) if t > start + 1.0 else 1
    bw, bh = 420 * q, 96 * q
    d.rounded_rectangle([pw / 2 - bw / 2, 640 - bh / 2, pw / 2 + bw / 2, 640 + bh / 2], 48, fill=TEAL)
    d.text((pw / 2, 640), "НАПИСАТЬ", font=fnt(40, 900), fill=BLACK, anchor="mm")
    for i in range(3):
        y = 760 + i * 140
        d.rounded_rectangle([50, y, pw - 50, y + 120], 24, fill=(30, 40, 50))
        d.rounded_rectangle([70, y + 20, 170, y + 100], 14, fill=(60, 75, 70))
        d.text((195, y + 40), ["2 спальни · 7 мин", "Студия · 5 мин", "3 спальни · 10 мин"][i], font=fnt(28, 700),
               fill=WHITE, anchor="lm")
        d.text((195, y + 82), "до Харама · Рамадан", font=fnt(24, 500), fill=GREY, anchor="lm")
    p = ease_out(prog(t, start, 0.7))
    rot = -10 + 6 * p
    out = ph_img.rotate(rot, expand=True, resample=Image.BICUBIC)
    return out, p


# ---------- монтаж ----------
SCENES = []


def scene(dur):
    def deco(fn):
        SCENES.append((fn, dur))
        return fn
    return deco


@scene(4.2)
def s1(t):
    img = graded_footage(t, 51, 4.2)
    kinetic(img, t, 0.2, [[("Через", "w"), ("51", "w"), ("день", "g")],
                          [("в", "g"), ("Медину", "w"), ("приедут", "g")],
                          [("миллионы", "w"), ("паломников", "g")]])
    return img


@scene(3.4)
def s2(t):
    img = big_number(t, 0.0, "51")
    kinetic(img, t, 0.9, [[("день", "w"), ("до", "g"), ("Рамадана", "w")]], x=W / 2 - 300, y=1110, size=64)
    return img


@scene(5.0)
def s3(t):
    img = map_scene(t, 0.0, 5.0)
    kinetic(img, t, 0.3, [[("И", "g"), ("почти", "g"), ("все", "w")],
                          [("будут", "g"), ("искать", "g"), ("жильё", "w")],
                          [("в", "g"), ("последнюю", "w"), ("неделю", "w")]], y=1440, size=70)
    return img


@scene(4.6)
def s4(t):
    img = graded_footage(t, 52, 4.6, zoom=0.06)
    card, sh, q = doc_card(t, 0.0)
    y = int(200 + (1 - q) * 900)
    x = (W - card.width) // 2
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)), (x + 20, y + 30))
    img.alpha_composite(card, (x, y))
    kinetic(img, t, 1.9, [[("Сейчас", "w"), ("ещё", "g"), ("можно", "g")],
                          [("выбрать", "w")]], y=1380, size=76)
    return img


@scene(4.0)
def s5(t):
    img = graded_footage(t, 53, 4.0, zoom=0.14)
    kinetic(img, t, 0.2, [[("Потом", "w"), ("берёшь", "g")],
                          [("то,", "g"), ("что", "g"), ("осталось", "w")]], y=1180, size=80)
    kinetic(img, t, 1.8, [[("В", "w"), ("том", "w"), ("числе", "w")], [("и", "g"), ("ты", "g")]], y=1480, size=80)
    return img


@scene(5.0)
def s6(t):
    img = Image.new("RGBA", (W, H), BLACK + (255,))
    # мягкое пятно света
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W / 2 - 420, 300, W / 2 + 420, 1300], fill=TEAL + (60,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    ph, p = phone(t, 0.0)
    img.alpha_composite(ph, (int((W - ph.width) / 2), int(130 + (1 - p) * 700)))
    kinetic(img, t, 1.0, [[("Хочешь", "w"), ("квартиру", "w")], [("рядом", "g"), ("с", "g"), ("Харамом?", "g")]],
            y=1500, size=70)
    kinetic(img, t, 2.2, [[("Напиши", "w"), ("мне", "w"), ("в", "g"), ("Telegram", "w")]], y=1690, size=58)
    return img


def render(out, stills=None):
    if stills:
        os.makedirs(stills, exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "26", "-maxrate", "6M", "-bufsize", "12M",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    T = 0.0
    for si, (fn, dur) in enumerate(SCENES):
        n = int(dur * FPS)
        for i in range(n):
            t = i / FPS
            fr = grain(fn(t), T + t)
            # затемнение на стыках сцен
            edge = min(i, n - 1 - i) / FPS
            if edge < 0.15:
                fr = Image.blend(Image.new("RGBA", (W, H), BLACK + (255,)), fr, edge / 0.15)
            rgb = fr.convert("RGB")
            proc.stdin.write(rgb.tobytes())
            if stills and i == int(n * 0.85):
                rgb.save(os.path.join(stills, f"{si + 1:02d}.jpg"), quality=85)
        T += dur
    proc.stdin.close()
    proc.wait()


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
