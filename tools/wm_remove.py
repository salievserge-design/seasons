#!/usr/bin/env python3
"""
Удаление полупрозрачных водяных знаков «Kommersant / Kommersant Photo».

Ручные области + автоматическая маска по остаточному сигналу:
  * область водяного знака берётся с запасом по координатам (несколько пикселей);
  * внутри области маска = только реальные светлые штрихи букв
    (локальный медианный фон + гейт по яркости), поэтому разметка, отбойники
    и тёмные детали не затрагиваются;
  * восстановление — Telea inpaint по точной маске (проверено визуально).

Использование:
    python3 tools/wm_remove.py                    # все файлы из WATERMARKS
    python3 tools/wm_remove.py path/to/photo.jpg   # конкретный файл (области — по имени)
"""
import os
import sys
import json
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (x0, y0, x1, y1) в координатах исходного файла
WATERMARKS = {
    "KMO_176839_00203_1.jpg": {
        "areas": [(428, 355, 528, 394), (784, 656, 995, 697)],
        "bg_gate": (6, 45),      # допустимый избыток яркости над локальным фоном
        "max_gray": 178,         # не трогаем яркую разметку
    },
}


def build_mask(gray, areas, bg_gate, max_gray):
    mask = np.zeros(gray.shape, np.uint8)
    lo, hi = bg_gate
    for (x0, y0, x1, y1) in areas:
        sub = gray[y0:y1, x0:x1].astype(np.float32)
        k = max(9, (min(sub.shape[:2]) // 2) * 2 + 1)
        bg = cv2.medianBlur(sub.astype(np.uint8), min(31, k)).astype(np.float32)
        resid = sub - bg
        m = ((resid > lo) & (resid < hi) & (sub < max_gray)).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=1)
        mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], m)
    return mask


def clean(src, cfg):
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"не читается: {src}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mask = build_mask(gray, cfg["areas"], cfg["bg_gate"], cfg["max_gray"])
    # inpaint только внутри расширенных прямоугольников (по маске), края — с запасом
    out = img.copy()
    for (x0, y0, x1, y1) in cfg["areas"]:
        pad = 8
        X0, Y0 = max(0, x0 - pad), max(0, y0 - pad)
        X1, Y1 = min(img.shape[1], x1 + pad), min(img.shape[0], y1 + pad)
        sub_img = out[Y0:Y1, X0:X1]
        sub_mask = mask[Y0:Y1, X0:X1]
        if sub_mask.any():
            out[Y0:Y1, X0:X1] = cv2.inpaint(sub_img, sub_mask, 3, cv2.INPAINT_TELEA)
    return out, mask


def process_file(src, dst=None, debug=False):
    name = os.path.basename(src)
    cfg = WATERMARKS.get(name)
    if cfg is None:
        print(f"{name}: водяных знаков в базе нет — пропуск")
        return None
    out, mask = clean(src, cfg)
    dst = dst or os.path.join(os.path.dirname(src), os.path.splitext(name)[0] + "_clean.jpg")
    cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, 97])
    print(f"{name} -> {os.path.basename(dst)}: очищено областей {len(cfg['areas'])}")
    if debug:
        dbg = os.path.join("/tmp", "wmdbg_" + os.path.splitext(name)[0] + ".png")
        vis = out.copy()
        vis[mask > 0] = (0, 0, 255)
        cv2.imwrite(dbg, vis)
        print(f"   debug-маска: {dbg}")
    return dst


def process_all():
    res = {}
    for name in WATERMARKS:
        src = os.path.join(ROOT, name)
        if os.path.exists(src):
            res[name] = process_file(src, debug=True)
    json.dump({k: os.path.basename(v) for k, v in res.items() if v},
              open(os.path.join(ROOT, "tools", "watermark_report.json"), "w"),
              ensure_ascii=False, indent=2)
    return res


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for p in sys.argv[1:]:
            process_file(p, debug=True)
    else:
        process_all()
