"""Демо серии «Найди подвох»: инсценированная переписка в стиле мессенджера.
Без картинок и без съёмки: всё рисуется кодом.
python3 chat_demo.py OUT.mp4
"""
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from make_episode import (FPS, SR, W, H, WHITE, TG, clamp, ease_back, ease_out, fnt, prog, sfx, tg_button)

OUT = sys.argv[1] if len(sys.argv) > 1 else "chat-demo.mp4"
BG = (15, 23, 33)
ME = (43, 82, 120)
THEM = (32, 44, 58)
RED = (235, 64, 52)

# (время появления, кто, текст). Перед сообщениями «them» показываем «печатает…»
MSGS = [
    (0.9, "me", "Ас-саляму алейкум! Есть квартира на Рамадан? Нас 5 человек"),
    (2.6, "them", "Ва алейкум ас-салям! Есть. 2 минуты до Харама"),
    (4.1, "them", "10 ночей: 9 000 риалов"),
    (5.8, "me", "Можно посмотреть квартиру по видеозвонку?"),
    (7.6, "them", "Брат, времени нет. Желающих очень много"),
    (9.2, "them", "Переведи всю сумму сегодня, иначе отдам другим"),
]
Q_T = 10.6        # «Найди подвох» + отсчёт
REVEAL = [(14.0, 4, "Отказ от видеозвонка"), (15.6, 5, "100% сразу + давление")]
STAMP_T = 17.4
END_T = 19.0
DUR = 25.0


def wrap(text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


F_MSG = fnt(44, 500)
LINE = 58
PAD = 30
MAXW = 720


def bubble_size(text):
    ls = wrap(text, F_MSG, MAXW)
    w = max(F_MSG.getlength(l) for l in ls) + 2 * PAD
    return ls, int(w), int(len(ls) * LINE + 2 * PAD - 6)


LAYOUT = []
y = 290
for t, who, text in MSGS:
    ls, bw, bh = bubble_size(text)
    x = W - 50 - bw if who == "me" else 50
    LAYOUT.append((t, who, ls, x, y, bw, bh))
    y += bh + (100 if len(LAYOUT) == 5 else 26)


def background():
    ys = np.linspace(0, 1, H)[:, None, None]
    a, b = np.array([18, 30, 44]), np.array([10, 15, 22])
    img = Image.fromarray((a * (1 - ys) + b * ys).repeat(W, axis=1).astype(np.uint8), "RGB").convert("RGBA")
    pat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    rng = np.random.default_rng(3)
    for _ in range(70):  # еле заметный узор, как обои чата
        cx, cy, r = rng.integers(0, W), rng.integers(220, H), rng.integers(8, 22)
        pd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 14), width=3)
    img.alpha_composite(pat)
    d = ImageDraw.Draw(img)
    # шапка
    d.rectangle([0, 0, W, 220], fill=(23, 33, 45))
    d.line([0, 220, W, 220], fill=(0, 0, 0), width=2)
    d.text((60, 125), "‹", font=fnt(90, 400), fill=(110, 170, 230), anchor="lm")
    d.ellipse([130, 75, 230, 175], fill=(200, 120, 60))
    d.text((180, 125), "К", font=fnt(50, 800), fill=WHITE, anchor="mm")
    d.text((260, 100), "Квартиры у Харама", font=fnt(46, 700), fill=WHITE, anchor="lm")
    d.text((260, 152), "был(а) недавно", font=fnt(34, 500), fill=(130, 150, 170), anchor="lm")
    return img


BASE = background()


def draw_bubble(img, who, ls, x, y, bw, bh, p, dim=1.0):
    if p <= 0:
        return
    col = ME if who == "me" else THEM
    layer = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = int(255 * dim)
    d.rounded_rectangle([0, 0, bw, bh], 34, fill=col + (a,))
    for i, l in enumerate(ls):
        d.text((PAD, PAD + i * LINE), l, font=F_MSG, fill=(255, 255, 255, a))
    s = 0.6 + 0.4 * ease_back(p)
    lw, lh = max(1, int(layer.width * s)), max(1, int(layer.height * s))
    layer = layer.resize((lw, lh), Image.BICUBIC)
    ox = x if who == "them" else x + bw - lw
    img.alpha_composite(layer, (int(ox), int(y + (bh - lh) * 0.5)))


def typing(img, t, y):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, y, 210, y + 90], 34, fill=THEM)
    for i in range(3):
        k = 0.5 + 0.5 * math.sin(t * 9 - i * 0.9)
        d.ellipse([88 + i * 34 - 9, y + 45 - 9 - 6 * k, 88 + i * 34 + 9, y + 45 + 9 - 6 * k],
                  fill=(150, 170, 190, int(120 + 135 * k)))


def big_text(img, text, y, size, p, color=WHITE, stroke=(0, 0, 0)):
    if p <= 0:
        return
    s = ease_back(p)
    f = fnt(int(size * (0.5 + 0.5 * s)), 900)
    ImageDraw.Draw(img).text((W / 2, y), text, font=f, fill=color + (int(255 * clamp(p * 2)),), anchor="mm",
                             stroke_width=10, stroke_fill=stroke + (int(230 * clamp(p * 2)),))


def frame(t):
    img = BASE.copy()
    d = ImageDraw.Draw(img)
    reveal_on = t >= REVEAL[0][0] - 0.3
    flagged = {i for rt, i, _ in REVEAL if t >= rt}
    for i, (mt, who, ls, x, y, bw, bh) in enumerate(LAYOUT):
        if who == "them" and mt - 1.1 <= t < mt:
            typing(img, t, y)
        dim = 1.0 if (not reveal_on or i in flagged) else 0.35
        draw_bubble(img, who, ls, x, y, bw, bh, prog(t, mt, 0.35), dim)
    # подсветка красных флагов
    for rt, i, label in REVEAL:
        p = ease_out(prog(t, rt, 0.4))
        if p <= 0:
            continue
        _, who, ls, x, y, bw, bh = LAYOUT[i]
        g = 14
        d.rounded_rectangle([x - g, y - g, x + bw + g, y + bh + g], 40, outline=RED + (int(255 * p),), width=8)
        tag_f = fnt(38, 800)
        tw = tag_f.getlength(label) + 40
        ty = y + bh + g + 4
        d.rounded_rectangle([x - g, ty, x - g + tw, ty + 60], 18, fill=RED + (int(255 * p),))
        d.text((x - g + 20, ty + 30), label, font=tag_f, fill=(255, 255, 255, int(255 * p)), anchor="lm")
    # вопрос + отсчёт
    if Q_T <= t < REVEAL[0][0]:
        shade = Image.new("RGBA", (W, H), (0, 0, 0, int(150 * ease_out(prog(t, Q_T, 0.3)))))
        img.alpha_composite(shade)
        big_text(img, "НАЙДИ", 1380, 130, prog(t, Q_T, 0.4), (255, 205, 60))
        big_text(img, "ПОДВОХ", 1520, 150, prog(t, Q_T + 0.15, 0.4), (255, 205, 60))
        for k, n in enumerate("321"):
            st = Q_T + 0.6 + k * 0.9
            if st <= t < st + 0.9:
                big_text(img, n, 1730, 160, prog(t, st, 0.3))
    # штамп
    p = prog(t, STAMP_T, 0.3)
    if p > 0 and t < END_T:
        s = 1.8 - 0.8 * ease_out(p)
        st = Image.new("RGBA", (700, 240), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([10, 10, 690, 230], 30, outline=RED, width=14)
        sd.text((350, 120), "РАЗВОД", font=fnt(150, 900), fill=RED, anchor="mm")
        st = st.rotate(-12, expand=True, resample=Image.BICUBIC).resize(
            (int(st.width * s), int(st.height * s)), Image.BICUBIC)
        st.putalpha(st.getchannel("A").point(lambda v: int(v * clamp(p * 2))))
        img.alpha_composite(st, (int(W / 2 - st.width / 2), int(1790 - st.height / 2)))
    # финал: как правильно
    p = ease_out(prog(t, END_T, 0.4))
    if p > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 14, 20, int(235 * p))))
        d = ImageDraw.Draw(img)
        a = int(255 * p)
        d.text((W / 2, 430), "Как должно быть:", font=fnt(70, 900), fill=(255, 205, 60, a), anchor="mm")
        for k, line in enumerate(["Видеозвонок из квартиры", "Договор", "Задаток ~500 SAR, не 100%"]):
            q = ease_back(prog(t, END_T + 0.4 + k * 0.45, 0.4))
            if q <= 0:
                continue
            yy = 600 + k * 150
            d.ellipse([100, yy - 40, 180, yy + 40], fill=(40, 160, 95, int(255 * clamp(q))))
            d.line([118, yy, 135, yy + 18, 164, yy - 16], fill=WHITE, width=10)
            d.text((210, yy), line, font=fnt(int(52 * (0.6 + 0.4 * q)), 800), fill=(255, 255, 255, a), anchor="lm")
        q = ease_back(prog(t, END_T + 2.0, 0.45))
        if q > 0:
            b = tg_button(0.9)
            bb = b.resize((max(1, int(b.width * q)), max(1, int(b.height * q))), Image.BICUBIC)
            img.alpha_composite(bb, (int(W / 2 - bb.width / 2), int(1250 - bb.height / 2)))
    ImageDraw.Draw(img).text((W - 40, 250), "инсценировка", font=fnt(30, 600), fill=(255, 255, 255, 120),
                             anchor="rm")
    return img.convert("RGB")


def audio(path):
    rng = np.random.default_rng(1)
    out = np.zeros(int(DUR * SR) + SR)

    def put(name, t, g=1.0):
        x = sfx(name, rng) * g
        i = int(t * SR)
        out[i:i + len(x)] += x[: len(out) - i]

    for mt, *_ in MSGS:
        put("pop", mt)
    put("whoosh", Q_T)
    for k in range(3):
        put("tick", Q_T + 0.6 + k * 0.9, 2.5)
    for rt, *_ in REVEAL:
        put("swish_up", rt)
    put("thud", STAMP_T)
    put("whoosh", END_T)
    for k in range(3):
        put("pop", END_T + 0.4 + k * 0.45)
    put("ding", END_T + 2.0)
    out = out[: int(DUR * SR)]
    pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    wav = OUT + ".wav"
    audio(wav)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", OUT],
                         stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close()
    p.wait()
    import os
    os.remove(wav)
    print("ok", OUT)
