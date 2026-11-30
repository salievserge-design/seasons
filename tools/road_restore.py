#!/usr/bin/env python3
"""
Структурная фиксация дороги: инфраструктура берётся пиксельно из ИСХОДНИКА,
ИИ отвечает только за окружение (поля, лес, небо, снег на обочинах).

Зачем: при сезонной генерации модель склонна «переделывать» дорогу —
красить тёмный щебень разделительной полосы в белый бетон, заменять
гравийные обочины газоном, расширять проезжую часть. Это ломает
конструкцию. Здесь мы возвращаем дорогу из исходника.

Маска дороги строится по исходнику:
  * низкая насыщенность + низкий разброс каналов (асфальт/щебень/бетон);
  * исключение неба (компоненты, касающиеся верхней кромки);
  * заливка дырок, морфологическое закрытие, сглаживание краёв.

Использование:
    python3 tools/road_restore.py                 # все пары из реестра
    python3 tools/road_restore.py slug            # конкретный объект
    python3 tools/road_restore.py slug --dry      # только маска (для отладки)
"""
import json
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upscale_4k import get_sr  # нейросетевой апскейлер FSRCNN x4

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "_raw")
OUT = os.path.join(ROOT, "seasons_output")
SEASON_DIR = {"winter": "Зима", "spring": "Весна", "summer": "Лето", "autumn": "Осень"}

# где возвращаем дорогу из исходника (объекты с инженерной геометрией)
# только те объекты, где маска действительно совпадает с дорогой/обочинами
# (у 02, 10, 11, 15 маска захватывает поля или воду — там восстановление не применяем)
TARGETS = [
    "01-overpass", "03-aerial-junction", "04-aerial-cloverleaf", "05-overpass-slopes", "06-highway-curve",
    "07-highway-fork", "08-aerial-interchange2", "09-bridge-river",
    "13-highway-goldenhour", "14-highway-forest-curve",
]


def road_mask(img, thr_s=42, thr_spread=26, min_area=0.008, vmax=150):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    s = hsv[:, :, 1].astype(np.int16)
    v = hsv[:, :, 2].astype(np.int16)
    b, g, r = cv2.split(img.astype(np.int16))
    spread = np.maximum(np.maximum(b, g), r) - np.minimum(np.minimum(b, g), r)
    h_ = hsv[:, :, 0].astype(np.int16)
    greenish = (((g.astype(np.int16) - (r + b) / 2.0) > -2) |
                ((h_ > 28) & (h_ < 105) & (s > 16)))          # трава/листва — не трогаем
    m = ((s < thr_s) & (spread < thr_spread) & (v > 30) & (v < vmax) & ~greenish).astype(np.uint8) * 255

    # отсечь небо: всё, что связано с верхней кромкой и лежит в верхней половине
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    top_rows = max(2, int(img.shape[0] * 0.02))
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if y <= top_rows and a > img.shape[0] * img.shape[1] * 0.01:
            m[lab == i] = 0

    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8))

    # оставить только крупные связные области (дорога/обочины)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, 4] > img.shape[0] * img.shape[1] * min_area:
            keep[lab == i] = 255
    # залить внутренние дырки
    ff = keep.copy()
    h, w = keep.shape
    filler = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, filler, (0, 0), 255)
    keep = keep | cv2.bitwise_not(ff)
    return keep


def restore(slug, source_name, dry=False):
    src = cv2.imread(os.path.join(ROOT, source_name), cv2.IMREAD_COLOR)
    if src is None:
        print(f"  ! нет исходника {source_name}")
        return
    mask = road_mask(src)
    if dry:
        vis = src.copy()
        vis[mask > 0] = (0, 0, 255)
        cv2.imwrite(f"/tmp/roadmask_{slug}.jpg", cv2.addWeighted(src, .45, vis, .55, 0))
        print(f"{slug}: маска {mask.mean() / 255:.2%} -> /tmp/roadmask_{slug}.jpg")
        return

    H, W = src.shape[:2]
    feather = cv2.GaussianBlur(mask, (0, 0), 1.6).astype(np.float32) / 255.0
    for key, folder in SEASON_DIR.items():
        p = os.path.join(OUT, folder, slug + ".jpg")
        if not os.path.exists(p):
            continue
        var = cv2.imread(p, cv2.IMREAD_COLOR)
        vh, vw = var.shape[:2]
        if (vh, vw) != (H, W):
            # резкий исходник того же размера, что и вариант: апскейл нейросетью,
            # чтобы вставка дороги не была мыльной (никаких «лоскутов»)
            src_v = get_sr().upsample(src)
            if src_v.shape[:2] != (vh, vw):
                src_v = cv2.resize(src_v, (vw, vh), interpolation=cv2.INTER_AREA)
            feather_v = cv2.resize(feather, (vw, vh), interpolation=cv2.INTER_LINEAR)
        else:
            src_v, feather_v = src, feather
        # шов делаем мягче, но узким: резкость сохраняется
        feather_v = cv2.GaussianBlur(feather_v, (0, 0), 2.2)
        f = feather_v[:, :, None]
        merged = (src_v.astype(np.float32) * f + var.astype(np.float32) * (1 - f))
        cv2.imwrite(p, np.clip(merged, 0, 255).astype(np.uint8),
                    [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
        print(f"  {slug} [{folder}] — дорога возвращена из исходника")


def main():
    data = json.load(open(os.path.join(ROOT, "photos.json"), encoding="utf-8"))
    src_by_slug = {p["slug"]: p["source"] for p in data["photos"]}
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    targets = args if args else TARGETS
    for slug in targets:
        if slug not in src_by_slug:
            print(f"пропуск: {slug} нет в photos.json")
            continue
        restore(slug, src_by_slug[slug], dry=dry)


if __name__ == "__main__":
    main()
