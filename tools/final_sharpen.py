#!/usr/bin/env python3
"""
Финальная доводка резкости кадров 4K в seasons_output (на месте).

Проблема: база ИИ-генерации всего ~1260 px, после апскейла до 3840 кадр выглядит
«мутным». Здесь добавляется двухмасштабный микро-контраст: мелкие детали
(разметка, ограждения, щебень) читаются на 100 % просмотре, без ореолов.

    python3 tools/final_sharpen.py            # все 56 кадров
    python3 tools/final_sharpen.py path.jpg   # один файл
"""
import os, sys, glob
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "seasons_output")
Q = 92
A1, R1 = 0.45, 1.0    # мелкий контур
A2, R2 = 0.35, 2.4    # средний контур (структура покрытия)


def enhance(img):
    f = img.astype(np.float32)
    b1 = cv2.GaussianBlur(img, (0, 0), R1).astype(np.float32)
    b2 = cv2.GaussianBlur(img, (0, 0), R2).astype(np.float32)
    out = f + (f - b1) * A1 + (f - b2) * A2
    return np.clip(out, 0, 255).astype(np.uint8)


def save(path, img):
    cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, Q,
                            cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                            cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


def main():
    targets = sys.argv[1:]
    files = targets or sorted(glob.glob(os.path.join(OUT_DIR, "*", "*.jpg")))
    for p in files:
        img = cv2.imread(p, cv2.IMREAD_COLOR)
        if img is None:
            print(f"пропуск (не читается): {p}")
            continue
        out = enhance(img)
        save(p, out)
        s = cv2.Laplacian(cv2.cvtColor(out, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        print(f"{os.path.relpath(p, OUT_DIR):42} {out.shape[1]}x{out.shape[0]}  "
              f"резкость {s:.0f}  {os.path.getsize(p)/1e6:.2f} MB")


if __name__ == "__main__":
    main()
