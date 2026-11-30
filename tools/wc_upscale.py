#!/usr/bin/env python3
"""Апскейл акварельного набора до 3840 px по длинной стороне (FSRCNN x4 + q92 4:4:4).

Акварель — мягкая живопись, поэтому микро-шарпен НЕ применяется (он вернул бы
«фотографичность»); после SR только INTER_AREA до 4K и сохранение.
"""
import os, sys, glob
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upscale_4k import get_sr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "watercolor_out")
LONG = 3840


def up(img):
    h, w = img.shape[:2]
    if max(h, w) < LONG // 2:
        img = get_sr().upsample(img)
        h, w = img.shape[:2]
    s = LONG / max(h, w)
    if abs(s - 1) > 0.01:
        img = cv2.resize(img, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    return img


def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(OUT, "*", "*.jpg")))
    for p in files:
        img = cv2.imread(p, cv2.IMREAD_COLOR)
        if img is None:
            print("пропуск:", p); continue
        if max(img.shape[:2]) >= LONG:
            print(f"{os.path.relpath(p, OUT):44} уже 4K"); continue
        out = up(img)
        cv2.imwrite(p, out, [cv2.IMWRITE_JPEG_QUALITY, 92,
                             cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                             cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
        print(f"{os.path.relpath(p, OUT):44} {out.shape[1]}x{out.shape[0]}  "
              f"{os.path.getsize(p)/1e6:.2f} MB")


if __name__ == "__main__":
    main()
