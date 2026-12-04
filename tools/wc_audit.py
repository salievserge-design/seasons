#!/usr/bin/env python3
"""Аудит акварельного набора: полнота, разрешение, «фотографичность» (резкость)."""
import cv2, glob, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "watercolor_out")
IDS = ["01-overpass","02-aerial-interchange","03-aerial-junction","04-aerial-cloverleaf",
       "05-overpass-slopes","06-highway-curve","07-highway-fork","08-aerial-interchange2",
       "09-bridge-river","10-bridge-floodplain","11-aerial-autumn-forest",
       "13-highway-goldenhour","14-highway-forest-curve","15-aerial-fields",
       "16-highway-night-lights","17-voronezh-arch","18-korsakov-port","19-bridge-river-pan","20-bridge-river-side","21-highway-voronezh-region","22-bridge-sosna-river"]
SEASONS = ["Зима","Весна","Лето","Осень"]

missing, rows = [], []
for s in SEASONS:
    for i in IDS:
        p = os.path.join(OUT, s, i + ".jpg")
        if not os.path.exists(p):
            missing.append(f"{s}/{i}")
            continue
        im = cv2.imread(p)
        if im is None:
            missing.append(f"{s}/{i} (битый)")
            continue
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        rows.append((cv2.Laplacian(g, cv2.CV_64F).var(), f"{s}/{i}", max(im.shape[:2])))

print(f"готово: {len(rows)} из {len(IDS)*4}")
if missing:
    print("нет кадров:"); [print("  ", m) for m in missing]
if rows:
    print(f"средняя резкость: {sum(r[0] for r in rows)/len(rows):.0f}")
    print(f"мин/макс длинная сторона: {min(r[2] for r in rows)}/{max(r[2] for r in rows)}")
    dense = sorted([r for r in rows if r[0] > 1500], reverse=True)
    print("густые/фотографичные (>1500):", len(dense))
    [print(f"   {r[0]:.0f}  {r[1]}") for r in dense]
