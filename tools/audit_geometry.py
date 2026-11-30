#!/usr/bin/env python3
"""
Аудит соответствия сезонных кадров исходникам по ГЕОМЕТРИИ, а не по цвету.

Для каждого исходника и его 4 сезонных версий:
  * приводим к одному размеру;
  * считаем градиентную карту (структуру: кромки дорог, отбойники, опоры, откосы);
  * считаем NCC между структурой исходника и структуры варианта
    (по нормализованным картам, инвариантно к сезонной палитре);
  * считаем долю «жёстких» расхождений в зонах, где в исходнике асфальт,
    а в варианте появилось что-то иное (и наоборот) — прокси для
    «в разделительной полосе то асфальт, то трава, то бетон».

Печатает таблицу; файлы с наименьшим сходством — в порядке приоритета на перегенерацию.
"""
import json
import os
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "seasons_output")
SEASON_DIR = {"winter": "Зима", "spring": "Весна", "summer": "Лето", "autumn": "Осень"}
SIZE = (960, 640)


def structure(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(g, (0, 0), 1.0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = np.log1p(m)
    m = (m - m.mean()) / (m.std() + 1e-6)
    return m


def road_mask(img):
    """Грубая маска асфальта: низкая насыщенность + тёмный/серый тон."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    s, v = hsv[:, :, 1], hsv[:, :, 2]
    return ((s < 55) & (v < 165)).astype(np.float32)


def compare(src_path, var_path):
    a = cv2.resize(cv2.imread(src_path), SIZE, interpolation=cv2.INTER_AREA)
    b = cv2.resize(cv2.imread(var_path), SIZE, interpolation=cv2.INTER_AREA)
    sa, sb = structure(a), structure(b)
    ncc = float((sa * sb).mean() / (sa.std() * sb.std() + 1e-6))
    # расхождение «асфальт vs не-асфальт»
    ma, mb = road_mask(a), road_mask(b)
    diff = np.abs(ma - mb)
    return ncc, float(diff.mean())


def main():
    data = json.load(open(os.path.join(ROOT, "photos.json"), encoding="utf-8"))
    rows = []
    for p in data["photos"]:
        if p.get("skip"):
            continue
        src = os.path.join(ROOT, p["source"])
        if not os.path.exists(src):
            continue
        for key, folder in SEASON_DIR.items():
            v = os.path.join(OUT, folder, p["slug"] + ".jpg")
            if not os.path.exists(v):
                rows.append((p["slug"], folder, None, None))
                continue
            ncc, maskdiff = compare(src, v)
            rows.append((p["slug"], folder, ncc, maskdiff))

    print(f"{'объект':26} {'сезон':8} {'сходство':>9} {'асфальтΔ':>9}")
    print("-" * 58)
    for slug, folder, ncc, md in rows:
        if ncc is None:
            print(f"{slug:26} {folder:8} {'НЕТ ФАЙЛА':>9}")
        else:
            flag = "  <-- проверить" if (ncc < 0.42 or md > 0.16) else ""
            print(f"{slug:26} {folder:8} {ncc:9.3f} {md:9.3f}{flag}")

    vals = [r for r in rows if r[2] is not None]
    print("-" * 58)
    print(f"среднее сходство: {np.mean([v[2] for v in vals]):.3f}   "
          f"среднее Δасфальт: {np.mean([v[3] for v in vals]):.3f}")
    worst = sorted(vals, key=lambda r: r[2])[:6]
    print("\nхудшие по геометрии:")
    for slug, folder, ncc, md in worst:
        print(f"  {slug:26} {folder:8} сходство {ncc:.3f}  Δасфальт {md:.3f}")
    json.dump([{"slug": s, "season": f, "ncc": n, "road_diff": m}
               for s, f, n, m in vals],
              open(os.path.join(ROOT, "tools", "audit_report.json"), "w"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
