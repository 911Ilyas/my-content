"""Статичные кадры-образцы стиля для серий (обложка, середина, финал).
python3 style_stills.py OUT_DIR BG_IMAGE
BG_IMAGE: любой кадр Медины (размывается, служит фоном).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from make_episode import FONTS, W, H, WHITE, fnt, tg_button

OUT = sys.argv[1]
BGSRC = sys.argv[2]
KH = os.path.join(os.path.dirname(__file__), "..", "episodes", "khalid-01", "images")
os.makedirs(OUT, exist_ok=True)

GOLD = (255, 205, 60)
RED = (225, 55, 45)
PAPER = (250, 247, 238)
INKC = (35, 32, 30)


def mono(size, bold=False):
    return ImageFont.truetype(os.path.join(FONTS, "JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf"),
                              size)


def cover(path, blur=0, dark=0.0):
    im = Image.open(path).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s + 1), int(im.height * s + 1)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if dark:
        im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), dark)
    return im.convert("RGBA")


def shadow(img, box, r=30, blur=30, alpha=150, off=(0, 18)):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle([x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1]], r,
                                         fill=(0, 0, 0, alpha))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))


def ctext(img, xy, text, size, w=900, fill=WHITE, stroke=8, sfill=(0, 0, 0), anchor="mm"):
    ImageDraw.Draw(img).text(xy, text, font=fnt(size, w), fill=fill, anchor=anchor, stroke_width=stroke,
                             stroke_fill=sfill)


def save(img, name):
    img.convert("RGB").save(os.path.join(OUT, name), quality=90)


# ---------------- «Сколько стоит в Медине?» : чек ----------------
ITEMS = [("Авиабилеты туда-обратно", "2 800"), ("Виза + страховка", "600"), ("Жильё, 10 ночей", "3 500"),
         ("Еда", "1 000"), ("Транспорт", "400"), ("Сим-карта", "100")]
HOUSING = 2


def receipt(n_lines, total=False, mark=False, circle=False):
    rw, f, fb = 860, mono(36), mono(36, True)
    cols = int((rw - 90) / f.getlength("0"))
    rows = 6 + n_lines + (5 if total else 1)
    rh = 70 + rows * 58
    paper = Image.new("RGBA", (rw, rh + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(paper)
    d.rectangle([0, 20, rw, rh + 20], fill=PAPER)
    for x in range(0, rw, 30):  # зубчатые края
        d.polygon([(x, 20), (x + 15, 2), (x + 30, 20)], fill=PAPER)
        d.polygon([(x, rh + 20), (x + 15, rh + 38), (x + 30, rh + 20)], fill=PAPER)
    y = 70
    d.text((rw / 2, y), "МЕДИНА · ЧЕК №1", font=mono(44, True), fill=INKC, anchor="mm")
    y += 62
    d.text((rw / 2, y), "Умра из Москвы, 10 дней", font=f, fill=INKC, anchor="mm")
    y += 50
    d.text((rw / 2, y), "-" * cols, font=f, fill=(150, 145, 135), anchor="mm")
    y += 62
    for i, (name, val) in enumerate(ITEMS[:n_lines]):
        val = val + " SAR"
        dots = "." * max(2, cols - len(name) - len(val) - 2)
        line = f"{name} {dots} {val}"
        if mark and i == HOUSING:
            d.rectangle([30, y - 26, rw - 30, y + 26], fill=(255, 226, 90))
        d.text((45, y), line, font=fb if (mark and i == HOUSING) else f, fill=INKC, anchor="lm")
        if circle and i == HOUSING:
            d.ellipse([20, y - 44, rw - 20, y + 44], outline=RED, width=7)
        y += 58
    if total:
        d.text((rw / 2, y), "=" * cols, font=f, fill=(150, 145, 135), anchor="mm")
        y += 75
        d.text((45, y), "ИТОГО", font=mono(64, True), fill=INKC, anchor="lm")
        d.text((rw - 45, y), "≈ 8 400 SAR", font=mono(64, True), fill=INKC, anchor="rm")
        y += 80
        d.text((rw / 2, y), "оценка автора · цены меняются", font=mono(28), fill=(120, 115, 105), anchor="mm")
    # лёгкая текстура бумаги
    a = np.array(paper).astype(np.int16)
    noise = np.random.default_rng(1).normal(0, 4, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + noise, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def place_receipt(img, rc, y, angle=-2):
    rc = rc.rotate(angle, expand=True, resample=Image.BICUBIC)
    x = (W - rc.width) // 2
    shadow(img, (x + 20, y + 20, x + rc.width - 20, y + rc.height - 20), r=10, blur=28, alpha=170)
    img.alpha_composite(rc, (x, y))


def price_series():
    bg = cover(BGSRC, blur=18, dark=0.55)
    # 1. обложка
    img = bg.copy()
    ctext(img, (W / 2, 330), "СКОЛЬКО", 150, fill=GOLD, stroke=10)
    ctext(img, (W / 2, 480), "СТОИТ", 150, fill=GOLD, stroke=10)
    ctext(img, (W / 2, 640), "умра из Москвы", 76, w=800)
    ctext(img, (W / 2, 735), "на 10 дней?", 76, w=800)
    place_receipt(img, receipt(2), 960, angle=4)
    save(img, "price-1-cover.jpg")
    # 2. чек печатается, строка жилья выделена
    img = bg.copy()
    place_receipt(img, receipt(4, mark=True), 230)
    ctext(img, (W / 2, 1560), "а вот это", 70, w=800)
    ctext(img, (W / 2, 1650), "САМАЯ БОЛЬШАЯ", 84, fill=GOLD)
    ctext(img, (W / 2, 1745), "строка", 70, w=800)
    save(img, "price-2-middle.jpg")
    # 3. итог + призыв
    img = bg.copy()
    place_receipt(img, receipt(6, total=True, circle=True), 120, angle=-1.5)
    ctext(img, (W / 2, 1290), "Жильё можно найти дешевле,", 50, w=800, stroke=6)
    ctext(img, (W / 2, 1355), "если знать где", 50, w=800, stroke=6)
    b = tg_button(0.8)
    img.alpha_composite(b, ((W - b.width) // 2, 1440))
    save(img, "price-3-end.jpg")


# ---------------- «Халид из Медины» ----------------
def key_icon(d, x, y, s, col):
    d.ellipse([x, y, x + 34 * s, y + 34 * s], outline=col, width=int(7 * s))
    d.rectangle([x + 30 * s, y + 13 * s, x + 80 * s, y + 21 * s], fill=col)
    d.rectangle([x + 62 * s, y + 21 * s, x + 69 * s, y + 33 * s], fill=col)
    d.rectangle([x + 73 * s, y + 21 * s, x + 80 * s, y + 30 * s], fill=col)


def khalid_series():
    # 1. обложка: вопрос в 1 слово
    img = cover(os.path.join(KH, "3-sitting.jpg"))
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for yy in range(700):
        gd.line([0, yy, W, yy], fill=(0, 0, 0, int(170 * (1 - yy / 700))))
    img.alpha_composite(grad)
    ctext(img, (W / 2, 300), "ДЁШЕВО?", 165, fill=WHITE, stroke=6)
    ctext(img, (W / 2, 450), "нашёл квартиру на 30% дешевле", 46, w=700, stroke=5)
    save(img, "khalid-1-cover.jpg")
    # 2. история: одно большое слово субтитра + плашка героя
    img = cover(os.path.join(KH, "2-phone.jpg"))
    d = ImageDraw.Draw(img)
    ctext(img, (W / 2, 1380), "перевёл", 140, w=800, stroke=10)
    tag = Image.new("RGBA", (560, 120), (0, 0, 0, 0))
    td = ImageDraw.Draw(tag)
    td.rounded_rectangle([0, 0, 559, 119], 60, fill=(20, 60, 45, 230))
    td.text((40, 60), "Гость · 1-й раз в Медине", font=fnt(36, 700), fill=WHITE, anchor="lm")
    img.alpha_composite(tag, (60, 180))
    save(img, "khalid-2-story.jpg")
    # 3. совет Халида + Telegram
    img = cover(os.path.join(KH, "5-pointing.jpg"))
    d = ImageDraw.Draw(img)
    card = (90, 1040, W - 90, 1500)
    shadow(img, card, r=36)
    d.rounded_rectangle(card, 36, fill=PAPER)
    d.rounded_rectangle([card[0], card[1], card[2], card[1] + 110], 36, fill=(20, 60, 45))
    d.rectangle([card[0], card[1] + 70, card[2], card[1] + 110], fill=(20, 60, 45))
    key_icon(d, card[0] + 40, card[1] + 38, 1.0, (225, 180, 70))
    d.text((card[0] + 150, card[1] + 56), "Совет Халида", font=fnt(54, 900), fill=WHITE, anchor="lm")
    for k, line in enumerate(["Видеозвонок из квартиры", "Договор", "Задаток ~500 SAR, не 100%"]):
        yy = card[1] + 180 + k * 100
        d.ellipse([card[0] + 40, yy - 30, card[0] + 100, yy + 30], fill=(40, 160, 95))
        d.line([card[0] + 55, yy, card[0] + 67, yy + 13, card[0] + 88, yy - 12], fill=WHITE, width=8)
        d.text((card[0] + 130, yy), line, font=fnt(48, 800), fill=INKC, anchor="lm")
    b = tg_button(0.8)
    img.alpha_composite(b, ((W - b.width) // 2, 1500))
    save(img, "khalid-3-advice.jpg")


# ---------------- кандидаты в новые серии (обложки) ----------------
def new_series():
    # А. Переезд в Медину: «досье»
    img = cover(BGSRC, blur=10, dark=0.5)
    ctext(img, (W / 2, 250), "ПЕРЕЕЗД", 140, fill=GOLD)
    ctext(img, (W / 2, 390), "В МЕДИНУ", 140, fill=GOLD)
    ctext(img, (W / 2, 520), "Можно ли просто приехать и жить?", 50, w=700, stroke=6)
    d = ImageDraw.Draw(img)
    for k, (t1, t2) in enumerate([("РАБОТА", "рабочая виза"), ("УЧЁБА", "университет"),
                                  ("ИКАМА", "премиум-резидентство")]):
        y = 720 + k * 300
        box = (110, y, W - 110, y + 240)
        shadow(img, box, r=28, alpha=120)
        d.rounded_rectangle(box, 28, fill=PAPER)
        d.rounded_rectangle([box[0], box[1], box[0] + 30, box[3]], 14, fill=(20, 60, 45))
        d.text((box[0] + 80, y + 85), f"ПУТЬ {k + 1}: {t1}", font=fnt(58, 900), fill=INKC, anchor="lm")
        d.text((box[0] + 80, y + 165), t2, font=fnt(42, 600), fill=(100, 95, 90), anchor="lm")
    ctext(img, (W / 2, 1720), "серия · жить в Медине", 40, w=600, stroke=5, fill=(230, 230, 230))
    save(img, "new-A-pereezd.jpg")
    # Б. Медина: важное за неделю (новостной формат)
    img = cover(BGSRC, blur=0, dark=0.25)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1180, W, 1300], fill=(20, 60, 45))
    d.rectangle([0, 1180, 330, 1300], fill=RED)
    d.text((165, 1240), "МЕДИНА", font=fnt(54, 900), fill=WHITE, anchor="mm")
    d.text((370, 1240), "ВАЖНОЕ ЗА НЕДЕЛЮ", font=fnt(54, 900), fill=WHITE, anchor="lm")
    d.rectangle([0, 1300, W, 1560], fill=(255, 255, 255, 240))
    d.text((60, 1370), "Рамадан 2027: когда начнётся", font=fnt(50, 800), fill=INKC, anchor="lm")
    d.text((60, 1440), "и что это значит для жилья", font=fnt(50, 800), fill=INKC, anchor="lm")
    d.text((60, 1510), "3 новости · 40 секунд", font=fnt(36, 600), fill=(110, 110, 110), anchor="lm")
    d.rounded_rectangle([60, 180, 400, 260], 40, fill=(0, 0, 0, 160))
    d.ellipse([90, 207, 116, 233], fill=RED)
    d.text((140, 220), "выпуск №1", font=fnt(38, 700), fill=WHITE, anchor="lm")
    save(img, "new-B-novosti.jpg")
    # В. Вопрос брату из Медины
    img = cover(BGSRC, blur=14, dark=0.45)
    d = ImageDraw.Draw(img)
    box = (80, 560, W - 80, 980)
    shadow(img, box, r=40)
    d.rounded_rectangle(box, 40, fill=WHITE)
    d.ellipse([120, 600, 220, 700], fill=(120, 140, 160))
    d.text((170, 650), "А", font=fnt(50, 800), fill=WHITE, anchor="mm")
    d.text((250, 625), "abdulla_kzn", font=fnt(36, 800), fill=INKC, anchor="lm")
    d.text((250, 675), "комментарий", font=fnt(30, 500), fill=(140, 140, 140), anchor="lm")
    for k, line in enumerate(["Брат, едем с тремя детьми.", "Лучше жить у Харама", "или подальше, но просторнее?"]):
        d.text((120, 770 + k * 62), line, font=fnt(46, 600), fill=INKC, anchor="lm")
    ctext(img, (W / 2, 330), "ВОПРОС", 150, fill=GOLD)
    ctext(img, (W / 2, 460), "брату из Медины", 64, w=800)
    ctext(img, (W / 2, 1150), "ОТВЕЧАЮ", 110, fill=WHITE)
    ctext(img, (W / 2, 1270), "честно, по опыту", 50, w=700, stroke=6)
    save(img, "new-C-vopros.jpg")


if __name__ == "__main__":
    price_series()
    khalid_series()
    new_series()
    print("ok")
