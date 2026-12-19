#!/usr/bin/env python3
"""Сборка эпизода из картинок персонажа: Ken Burns, моушн-графика, субтитры по словам, звуковые эффекты.

Запуск: python3 make_episode.py EPISODE_DIR [VOICE.wav|m4a|mp3]
В EPISODE_DIR лежит config.py (SCENES, CAPTIONS, OVERLAYS, SFX, AMBIENCE, DUR) и папка images/.
Без голоса получается черновик с эффектами и субтитрами по плановым таймингам.
"""
import importlib.util
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
W, H, FPS, SR = 1080, 1920, 30, 48000

GOLD = (255, 205, 60)
WHITE = (255, 255, 255)
INK = (20, 20, 22)
RED = (220, 50, 50)
GREEN = (40, 160, 95)
TG = (42, 171, 238)


from functools import lru_cache


@lru_cache(maxsize=None)
def fnt(size, w=800):
    size = max(2, int(size))
    f = ImageFont.truetype(os.path.join(FONTS, "Montserrat.ttf"), size)
    f.set_variation_by_axes([w])
    return f


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, s, d):
    return clamp((t - s) / d)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2


def ease_io(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


# ---------- картинки ----------
_IMG = {}


def load(path):
    if path not in _IMG:
        im = Image.open(path).convert("RGB")
        im = im.resize((int(W * 1.18), int(W * 1.18 * im.height / im.width)), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
        _IMG[path] = im
    return _IMG[path]


def kenburns(sc, t, desat=0.0, shake=0.0):
    im = load(sc["img"])
    lt = (t - sc["start"]) / (sc["end"] - sc["start"])
    lt = ease_io(lt) * 0.85 + lt * 0.15
    z = sc.get("z0", 1.0) + (sc.get("z1", 1.08) - sc.get("z0", 1.0)) * lt
    cw, ch = W / z * (im.width / (W * 1.18)), H / z * (im.width / (W * 1.18))
    cw, ch = im.width / (1.18 * z) * 1.0, im.width / (1.18 * z) * H / W
    fx, fy = sc.get("focus", (0.5, 0.5))
    px, py = sc.get("pan", (0, 0))
    cx = im.width * fx + px * lt * 60
    cy = im.height * fy + py * lt * 60
    # лёгкое «дыхание» камеры
    cx += math.sin(t * 0.9) * 3
    cy += math.cos(t * 0.7) * 3
    if shake:
        cx += math.sin(t * 90) * 14 * shake
        cy += math.cos(t * 77) * 10 * shake
    cx = clamp(cx, cw / 2, im.width - cw / 2)
    cy = clamp(cy, ch / 2, im.height - ch / 2)
    fr = im.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H), Image.BICUBIC)
    if desat:
        fr = ImageEnhance.Color(fr).enhance(1 - desat)
        fr = ImageEnhance.Brightness(fr).enhance(1 - desat * 0.25)
    return fr.convert("RGBA")


def vignette_bottom(img):
    ys = np.linspace(0, 1, H)
    a = (np.clip((ys - 0.55) / 0.45, 0, 1) ** 1.6 * 170).astype(np.uint8)
    top = (np.clip((0.16 - ys) / 0.16, 0, 1) * 120).astype(np.uint8)
    m = Image.fromarray(np.repeat(np.maximum(a, top)[:, None], W, axis=1), "L")
    blk = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    blk.putalpha(m)
    img.alpha_composite(blk)
    return img


# ---------- субтитры по словам ----------
def captions(img, t, caps, y=1500):
    d = ImageDraw.Draw(img)
    for s, e, text in caps:
        if not (s <= t < e + 0.15):
            continue
        words = text.split()
        n = len(words)
        cur = min(n - 1, int((t - s) / max(0.01, (e - s)) * n))
        f = fnt(74, 900)
        lines, line = [], []
        for w in words:
            if f.getlength(" ".join(line + [w])) > 900 and line:
                lines.append(line)
                line = []
            line.append(w)
        lines.append(line)
        pop = ease_back(prog(t, s, 0.18))
        k = 0
        for li, ln in enumerate(lines):
            total = f.getlength(" ".join(ln))
            x = (W - total) / 2
            yy = y + li * 92 + (1 - pop) * 20
            for w in ln:
                col = GOLD if k == cur else WHITE
                if k > cur:
                    col = (255, 255, 255)
                d.text((x, yy), w, font=f, fill=col, stroke_width=8, stroke_fill=(0, 0, 0))
                x += f.getlength(w + " ")
                k += 1


# ---------- моушн-графика ----------
def ov_title(img, t, o):
    p = ease_back(prog(t, o["t"], 0.35))
    if p <= 0 or t > o["end"]:
        return
    a = 1 - prog(t, o["end"] - 0.3, 0.3)
    d = ImageDraw.Draw(img)
    f = fnt(int(70 * p), 900)
    tw = f.getlength(o["text"])
    y = 210
    d.rounded_rectangle([(W - tw) / 2 - 36, y - 60, (W + tw) / 2 + 36, y + 60], 26, fill=RED + (int(240 * a),))
    d.text((W / 2, y), o["text"], font=f, fill=WHITE + (int(255 * a),), anchor="mm")


def ov_nametag(img, t, o):
    p = ease_back(prog(t, o["t"], 0.35))
    if p <= 0 or t > o["end"]:
        return
    a = 1 - prog(t, o["end"] - 0.3, 0.3)
    d = ImageDraw.Draw(img)
    x, y = o["xy"]
    tx, ty = o["tag_xy"]
    lp = ease_out(prog(t, o["t"], 0.4))
    d.line([(x, y), (x + (tx - x) * lp, y + (ty - y) * lp)], fill=WHITE + (int(255 * a),), width=6)
    d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=WHITE + (int(255 * a),))
    f1, f2 = fnt(int(64 * p), 900), fnt(int(34 * p), 600)
    w = max(f1.getlength(o["name"]), f2.getlength(o["sub"])) + 60
    d.rounded_rectangle([tx, ty - 70, tx + w, ty + 62], 24, fill=(255, 255, 255, int(235 * a)))
    d.text((tx + 30, ty - 30), o["name"], font=f1, fill=INK + (int(255 * a),), anchor="lm")
    d.text((tx + 30, ty + 28), o["sub"], font=f2, fill=(90, 90, 90, int(255 * a)), anchor="lm")


def ov_notify(img, t, o):
    p = ease_out(prog(t, o["t"], 0.35))
    if p <= 0 or t > o["end"]:
        return
    a = 1 - prog(t, o["end"] - 0.3, 0.3)
    d = ImageDraw.Draw(img)
    x0, x1 = 70, W - 70
    y = 150 + (1 - p) * -260
    d.rounded_rectangle([x0, y, x1, y + 200], 40, fill=(245, 245, 247, int(245 * a)))
    d.rounded_rectangle([x0 + 30, y + 40, x0 + 130, y + 140], 24, fill=GREEN + (int(255 * a),))
    d.line([(x0 + 55, y + 92), (x0 + 75, y + 112), (x0 + 108, y + 70)], fill=WHITE + (int(255 * a),), width=10)
    d.text((x0 + 160, y + 62), o["title"], font=fnt(40, 800), fill=INK + (int(255 * a),), anchor="lm")
    d.text((x0 + 160, y + 124), o["body"], font=fnt(36, 500), fill=(70, 70, 70, int(255 * a)), anchor="lm")
    d.text((x1 - 30, y + 62), "сейчас", font=fnt(28, 500), fill=(140, 140, 140, int(255 * a)), anchor="rm")
    hp = ease_out(prog(t, o["t"] + 0.6, 0.3))
    if hp > 0:  # подчёркивание «вся сумма»
        bx = x0 + 160 + fnt(36, 500).getlength(o["body"].split("вся")[0]) if "вся" in o["body"] else x0 + 160
        bw = fnt(36, 500).getlength("вся сумма")
        d.line([(bx, y + 150), (bx + bw * hp, y + 150)], fill=RED + (int(255 * a),), width=7)


def ov_stamp(img, t, o):
    p = prog(t, o["t"], 0.22)
    if p <= 0 or t > o["end"]:
        return
    a = 1 - prog(t, o["end"] - 0.3, 0.3)
    f = fnt(96, 900)
    tw = int(f.getlength(o["text"])) + 90
    st = Image.new("RGBA", (tw, 190), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([8, 8, tw - 8, 182], 20, outline=RED, width=14)
    sd.text((tw / 2, 96), o["text"], font=f, fill=RED, anchor="mm")
    rng = np.random.default_rng(5)
    g = Image.fromarray(((rng.random((190, tw)) > 0.18) * 255).astype(np.uint8))
    st.putalpha(Image.fromarray(np.minimum(np.array(st.getchannel("A")), np.array(g))).point(lambda v: int(v * a)))
    s = 1.7 - 0.7 * ease_out(p)
    st = st.rotate(o.get("rot", -10), expand=True, resample=Image.BICUBIC)
    st = st.resize((int(st.width * s), int(st.height * s)))
    x, y = o["xy"]
    img.alpha_composite(st, (int(x - st.width / 2), int(y - st.height / 2)))


def ov_checklist(img, t, o):
    if t < o["t"] or t > o["end"]:
        return
    a = 1 - prog(t, o["end"] - 0.3, 0.3)
    d = ImageDraw.Draw(img)
    y0 = o.get("y", 170)
    for i, (ti, txt) in enumerate(o["items"]):
        p = ease_back(prog(t, ti, 0.3))
        if p <= 0:
            continue
        y = y0 + i * 150
        x = 70 + (1 - ease_out(prog(t, ti, 0.3))) * -500
        f = fnt(50, 800)
        w = f.getlength(txt) + 170
        d.rounded_rectangle([x, y, x + w, y + 120], 30, fill=(255, 255, 255, int(240 * a)))
        cs = 34 * p
        d.ellipse([x + 60 - cs, y + 60 - cs, x + 60 + cs, y + 60 + cs], fill=GREEN + (int(255 * a),))
        if p > 0.6:
            d.line([(x + 44, y + 60), (x + 56, y + 74), (x + 78, y + 46)], fill=WHITE + (int(255 * a),), width=8)
        d.text((x + 115, y + 60), txt, font=f, fill=INK + (int(255 * a),), anchor="lm")


def ov_cta(img, t, o):
    p = ease_back(prog(t, o["t"], 0.4))
    if p <= 0:
        return
    d = ImageDraw.Draw(img)
    pulse = 1 + 0.035 * math.sin((t - o["t"]) * 7) if p >= 1 else p
    bw, bh = 820 * pulse, 150 * pulse
    y = o.get("y", 260)
    d.rounded_rectangle([W / 2 - bw / 2, y - bh / 2, W / 2 + bw / 2, y + bh / 2], 75, fill=TG)
    # бумажный самолётик
    px, py = W / 2 - bw / 2 + 85 * pulse, y
    s = 34 * pulse
    d.polygon([(px - s, py), (px + s, py - s * 0.8), (px + s * 0.4, py + s * 0.9)], fill=WHITE)
    d.text((W / 2 + 40, y), o["text"], font=fnt(int(52 * pulse), 900), fill=WHITE, anchor="mm")
    q = ease_out(prog(t, o["t"] + 0.5, 0.4))
    if q > 0:
        d.text((W / 2, y + 120), o["sub"], font=fnt(38, 700), fill=(255, 255, 255, int(255 * q)), anchor="mm",
               stroke_width=5, stroke_fill=(0, 0, 0, int(200 * q)))


OVERLAY_FN = {"title": ov_title, "nametag": ov_nametag, "notify": ov_notify, "stamp": ov_stamp,
              "checklist": ov_checklist, "cta": ov_cta}


# ---------- звук ----------
def sfx(name, rng):
    def env(n, attack, decay):
        e = np.ones(n)
        a = int(attack * SR)
        e[:a] = np.linspace(0, 1, a) if a else 1
        e *= np.exp(-np.arange(n) / (decay * SR))
        return e

    if name == "whoosh":
        n = int(0.5 * SR)
        x = rng.normal(0, 1, n)
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(n, 1 / SR)
        X *= np.exp(-((np.log(f + 1) - np.log(1400)) ** 2) / 0.9)
        x = np.fft.irfft(X, n)
        x *= np.sin(np.linspace(0, math.pi, n)) ** 2
        return x / np.abs(x).max() * 0.55
    if name == "pop":
        n = int(0.12 * SR)
        tt = np.arange(n) / SR
        fr = 700 * np.exp(-tt * 18) + 220
        return np.sin(2 * math.pi * np.cumsum(fr) / SR) * env(n, 0.002, 0.035) * 0.6
    if name == "ding":
        n = int(1.0 * SR)
        tt = np.arange(n) / SR
        x = np.sin(2 * math.pi * 1318 * tt) * env(n, 0.003, 0.35)
        d = int(0.13 * SR)
        x[d:] += np.sin(2 * math.pi * 1760 * tt[: n - d]) * env(n - d, 0.003, 0.4)
        return x * 0.35
    if name == "thud":
        n = int(0.45 * SR)
        tt = np.arange(n) / SR
        x = np.sin(2 * math.pi * (60 + 40 * np.exp(-tt * 25)) * tt) * env(n, 0.001, 0.12)
        x[: int(0.02 * SR)] += rng.normal(0, 0.5, int(0.02 * SR))
        return x * 0.9
    if name == "tick":
        n = int(0.05 * SR)
        return rng.normal(0, 1, n) * env(n, 0.0005, 0.006) * 0.35
    if name == "swish_up":
        n = int(0.35 * SR)
        tt = np.arange(n) / SR
        fr = 300 + 1800 * (tt / tt[-1]) ** 2
        x = np.sin(2 * math.pi * np.cumsum(fr) / SR) * np.sin(np.linspace(0, math.pi, n)) * 0.12
        return x + sfx("whoosh", rng)[:n] * 0.4
    raise ValueError(name)


def ambience(kind, dur, rng):
    n = int(dur * SR)
    if kind == "street":  # мягкий ветер: коричневый шум с медленной модуляцией
        x = np.cumsum(rng.normal(0, 1, n))
        x -= np.convolve(x, np.ones(4800) / 4800, mode="same")
        x /= np.abs(x).max() + 1e-9
        x *= 0.6 + 0.4 * np.sin(np.linspace(0, dur * 0.8, n))
        return x * 0.08
    if kind == "room":
        x = rng.normal(0, 1, n)
        x = np.convolve(x, np.ones(200) / 200, mode="same")
        return x / (np.abs(x).max() + 1e-9) * 0.03
    raise ValueError(kind)


def build_audio(cfg, path):
    rng = np.random.default_rng(1)
    n = int(cfg.DUR * SR)
    mix = np.zeros(n)
    for s, e, kind, g in cfg.AMBIENCE:
        a = ambience(kind, e - s, rng) * g
        fade = int(0.4 * SR)
        a[:fade] *= np.linspace(0, 1, fade)
        a[-fade:] *= np.linspace(1, 0, fade)
        i = int(s * SR)
        mix[i:i + len(a)] += a[: n - i]
    for t, name, g in cfg.SFX:
        x = sfx(name, rng) * g
        i = int(t * SR)
        mix[i:i + len(x)] += x[: max(0, n - i)]
    mix = np.clip(mix, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ---------- сборка ----------
def render(ep_dir, voice=None):
    spec = importlib.util.spec_from_file_location("cfg", os.path.join(ep_dir, "config.py"))
    cfg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cfg)
    for sc in cfg.SCENES:
        sc["img"] = os.path.join(ep_dir, "images", sc["img"]) if not os.path.isabs(sc["img"]) else sc["img"]
    out_dir = os.path.join(ep_dir, "out")
    os.makedirs(out_dir, exist_ok=True)
    silent = os.path.join(out_dir, "_video.mp4")
    fx = os.path.join(out_dir, "_fx.wav")
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for i in range(int(cfg.DUR * FPS)):
        t = i / FPS
        sc = next((s for s in cfg.SCENES if s["start"] <= t < s["end"]), cfg.SCENES[-1])
        shake = 0.0
        for st, sd in getattr(cfg, "SHAKES", []):
            if st <= t < st + sd:
                shake = 1 - (t - st) / sd
        desat = sc.get("desat", 0.0) * ease_out(prog(t, sc.get("desat_t", sc["start"]), 0.6))
        img = kenburns(sc, t, desat, shake)
        img = vignette_bottom(img)
        for o in cfg.OVERLAYS:
            OVERLAY_FN[o["type"]](img, t, o)
        captions(img, t, cfg.CAPTIONS)
        # переход: вспышка-зум на стыке сцен
        for s in cfg.SCENES[1:]:
            dt = t - s["start"]
            if -0.08 <= dt < 0.18:
                k = 1 - abs(dt - 0.0) / 0.18
                img = Image.blend(img, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.35 * clamp(k))
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    build_audio(cfg, fx)
    final = os.path.join(out_dir, "episode.mp4" if voice else "draft-no-voice.mp4")
    if voice:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", fx, "-i", voice, "-filter_complex",
               "[2:a]highpass=f=80,afftdn=nf=-25,loudnorm=I=-16:TP=-1.5:LRA=11[v];"
               "[1:a]volume=0.6[f];[v][f]amix=inputs=2:duration=first:normalize=0[a]",
               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
               "-movflags", "+faststart", final]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", fx, "-map", "0:v", "-map", "1:a",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", final]
    subprocess.run(cmd, check=True)
    os.remove(silent)
    return final


if __name__ == "__main__":
    print(render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
