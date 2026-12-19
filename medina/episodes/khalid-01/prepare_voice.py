#!/usr/bin/env python3
"""Монтаж голоса: убрать тишину в начале/конце, оговорку «пяти», сократить длинные паузы.
Печатает таблицу «старое время → новое время» для слов, по ней выставлены тайминги в config.py.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000

# куски речи (секунды исходной записи) и пауза ПОСЛЕ каждого куска
PIECES = [
    (2.62, 5.15, 0.30), (5.48, 9.02, 0.45), (9.16, 11.08, 0.25), (11.17, 12.52, 0.25), (12.78, 14.45, 0.55),
    (15.50, 17.04, 0.25), (17.12, 18.16, 0.20), (18.57, 19.57, 0.25),
    (20.04, 20.62, 0.04), (21.22, 22.23, 0.25),  # вырезана оговорка «пяти»
    (22.66, 23.79, 0.20), (24.01, 26.19, 0.45), (26.70, 28.41, 0.20), (28.54, 29.75, 0.0),
]


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def main(src, dst):
    x = load(src)
    room = x[int(0.5 * SR):int(2.3 * SR)]  # «тишина комнаты» для пауз
    out, mapping, pos = [], [], 0.0
    fade = int(0.012 * SR)
    for a, b, gap in PIECES:
        seg = x[int(a * SR):int(b * SR)].copy()
        seg[:fade] *= np.linspace(0, 1, fade)
        seg[-fade:] *= np.linspace(1, 0, fade)
        out.append(seg)
        mapping.append((a, b, pos))
        pos += len(seg) / SR
        if gap:
            out.append(room[: int(gap * SR)] * 0.5)
            pos += gap
    y = np.concatenate(out)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", dst],
                   input=y.astype(np.float32).tobytes(), check=True)
    print(f"длина: {len(y) / SR:.2f} c")
    json.dump(mapping, open(os.path.join(HERE, "voice-map.json"), "w"))
    return mapping


def remap(t, mapping):
    for a, b, p in mapping:
        if a - 0.05 <= t <= b + 0.05:
            return round(p + (t - a), 2)
    return None


if __name__ == "__main__":
    m = main(os.path.join(HERE, "voice.m4a"), os.path.join(HERE, "voice-edited.wav"))
    if len(sys.argv) > 1:  # words.json из распознавания: печать новых времён
        for seg in json.load(open(sys.argv[1])):
            print(" ".join(f"{w}@{remap(t + 0.2, m)}" for w, t in seg))
