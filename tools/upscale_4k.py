#!/usr/bin/env python3
"""
Постобработка и апскейл сезонных изображений до 4K (3840 px по длинной стороне).

Пайплайн:
  1) лёгкая киношная цветокоррекция (насыщенность/контраст/микроконтраст) без артефактов;
  2) апскейл нейросетью FSRCNN_x4 (OpenCV dnn_superres) — резкость вместо «мыла»;
  3) приведение к 4K (Lanczos) и сохранение JPEG высокого качества.

Использование:
    python3 tools/upscale_4k.py _raw/01-overpass__winter.jpg seasons_output/01-overpass/winter.jpg
    python3 tools/upscale_4k.py --all
"""
import os
import sys
import glob
import cv2
import numpy as np

MODEL = "/home/user/models/FSRCNN_x4.pb"
LONG_EDGE = 3840          # 4K UHD по длинной стороне
JPEG_QUALITY = 87
RAW_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_raw")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "seasons_output")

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
    # контраст + насыщенность в LAB (насыщенность трогаем аккуратно, чтобы не «пластилинить»)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    a = cv2.addWeighted(a, 1.05, np.full_like(a, 128), -0.05, 0)
    b = cv2.addWeighted(b, 1.05, np.full_like(b, 128), -0.05, 0)
    l = cv2.createCLAHE(clipLimit=1.15, tileGridSize=(8, 8)).apply(l)
    img = cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

    # микроконтраст (unsharp mask) — деликатно
    blur = cv2.GaussianBlur(img, (0, 0), 1.8)
    img = cv2.addWeighted(img, 1.12, blur, -0.12, 0)

    # лёгкая S-кривая по яркости
    f = img.astype(np.float32) / 255.0
    f = np.clip(f, 0, 1)
    f = f * f * (3.0 - 2.0 * f) * 0.35 + f * 0.65
    return np.clip(f * 255.0, 0, 255).astype(np.uint8)


def to_4k(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    if max(h, w) < LONG_EDGE // 2:
        img = get_sr().upsample(img)
        h, w = img.shape[:2]
    scale = LONG_EDGE / max(h, w)
    if abs(scale - 1.0) > 0.01:
        interp = cv2.INTER_LANCZOS4 if scale < 1 else cv2.INTER_CUBIC
        img = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=interp)
    return img


def process(src: str, dst: str) -> None:
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"не читается: {src}")
    out = to_4k(grade(img))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    ok = cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY,
                                cv2.IMWRITE_JPEG_OPTIMIZE, 1])
    if not ok:
        raise SystemExit(f"не записалось: {dst}")
    print(f"{os.path.basename(src)} -> {dst}  {out.shape[1]}x{out.shape[0]}  "
          f"{os.path.getsize(dst) / 1e6:.2f} MB")


def process_all() -> None:
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.jpg")))
    for f in files:
        base = os.path.basename(f)[:-4]
        group, season = base.split("__")
        process(f, os.path.join(OUT_DIR, group, f"{season}.jpg"))


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--all":
        process_all()
    elif len(sys.argv) == 3:
        process(sys.argv[1], sys.argv[2])
    else:
        raise SystemExit(__doc__)
