#!/usr/bin/env python3
"""
Постобработка и апскейл сезонных изображений до 4K (3840 px по длинной стороне).

Раскладка результата — по папкам сезонов:
    seasons_output/Зима/<slug>.jpg
    seasons_output/Весна/<slug>.jpg
    seasons_output/Лето/<slug>.jpg
    seasons_output/Осень/<slug>.jpg

Пайплайн:
  1) лёгкая киношная цветокоррекция (насыщенность/контраст/микроконтраст) без артефактов;
  2) апскейл нейросетью FSRCNN_x4 (OpenCV dnn_superres) — резкость вместо «мыла»;
  3) приведение к 4K (Lanczos) и сохранение JPEG высокого качества.

Использование:
    python3 tools/upscale_4k.py --all              # всё, что есть в _raw
    python3 tools/upscale_4k.py --all --replace    # очистить папки сезонов и собрать заново
    python3 tools/upscale_4k.py in.jpg out.jpg
"""
import os
import sys
import glob
import shutil
import cv2
import numpy as np

MODEL = "/home/user/models/FSRCNN_x4.pb"
LONG_EDGE = 3840
JPEG_QUALITY = 92

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "_raw")
OUT_DIR = os.path.join(ROOT, "seasons_output")

# ключ сезона в имени файла -> папка
SEASON_DIR = {"winter": "Зима", "spring": "Весна", "summer": "Лето", "autumn": "Осень"}
SEASON_ORDER = ["Зима", "Весна", "Лето", "Осень"]

_sr = None


def get_sr():
    global _sr
    if _sr is None:
        _sr = cv2.dnn_superres.DnnSuperResImpl_create()
        _sr.readModel(MODEL)
        _sr.setModel("fsrcnn", 4)
    return _sr


def grade(img: np.ndarray) -> np.ndarray:
    """Мягкая красочная обработка: насыщенность в LAB, локальный контраст, лёгкий S-контраст."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    a = cv2.addWeighted(a, 1.05, np.full_like(a, 128), -0.05, 0)
    b = cv2.addWeighted(b, 1.05, np.full_like(b, 128), -0.05, 0)
    l = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(16, 16)).apply(l)
    img = cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

    blur = cv2.GaussianBlur(img, (0, 0), 1.6)
    img = cv2.addWeighted(img, 1.06, blur, -0.06, 0)

    f = np.clip(img.astype(np.float32) / 255.0, 0, 1)
    f = f * f * (3.0 - 2.0 * f) * 0.35 + f * 0.65
    return np.clip(f * 255.0, 0, 255).astype(np.uint8)


def to_4k(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    if max(h, w) < LONG_EDGE // 2:
        img = get_sr().upsample(img)
        h, w = img.shape[:2]
    scale = LONG_EDGE / max(h, w)
    if abs(scale - 1.0) > 0.01:
        interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
        img = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=interp)
    return img


def process(src: str, dst: str) -> None:
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"не читается: {src}")
    out = to_4k(grade(img))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    ok = cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY,
                                cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    if not ok:
        raise SystemExit(f"не записалось: {dst}")
    print(f"{os.path.basename(src)} -> {os.path.relpath(dst, ROOT)}  "
          f"{out.shape[1]}x{out.shape[0]}  {os.path.getsize(dst) / 1e6:.2f} MB")


def process_all(replace=False):
    if replace:
        for d in SEASON_DIR.values():
            p = os.path.join(OUT_DIR, d)
            if os.path.isdir(p):
                shutil.rmtree(p)
    for f in sorted(glob.glob(os.path.join(RAW_DIR, "*.jpg"))):
        base = os.path.basename(f)[:-4]
        if "__" not in base:
            continue
        slug, season = base.rsplit("__", 1)
        folder = SEASON_DIR.get(season)
        if folder is None:
            print(f"пропуск (неизвестный сезон): {base}")
            continue
        process(f, os.path.join(OUT_DIR, folder, f"{slug}.jpg"))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--replace"]
    replace = "--replace" in sys.argv
    if args and args[0] == "--all":
        process_all(replace=replace)
    elif len(args) == 2:
        process(args[0], args[1])
    else:
        raise SystemExit(__doc__)
