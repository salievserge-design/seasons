#!/usr/bin/env python3
"""Галерея акварельного набора watercolor_out: 4 колонки (сезоны), прогресс N/56."""
import os, glob, time
CACHE_BUST = str(int(time.time()))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "watercolor_out")
SEASONS = ["Зима", "Весна", "Лето", "Осень"]
IDS = ["01-overpass","02-aerial-interchange","03-aerial-junction","04-aerial-cloverleaf",
       "05-overpass-slopes","06-highway-curve","07-highway-fork","08-aerial-interchange2",
       "09-bridge-river","10-bridge-floodplain","11-aerial-autumn-forest",
       "13-highway-goldenhour","14-highway-forest-curve","15-aerial-fields",
       "16-highway-night-lights","17-voronezh-arch","18-korsakov-port","19-bridge-river-pan","20-bridge-river-side","21-highway-voronezh-region","22-bridge-sosna-river"]
TOTAL = len(IDS) * 4

slugs = sorted({os.path.basename(p) for p in glob.glob(os.path.join(OUT, "*", "*.jpg"))})
have = sum(1 for s in SEASONS for sl in glob.glob(os.path.join(OUT, s, "*.jpg")))
ids = [i for i in IDS]

cards = []
for sl in ids:
    slug = sl + ".jpg"
    if slug not in slugs:
        continue
    if not slug:
        continue
    cells = []
    for s in SEASONS:
        f = os.path.join(OUT, s, slug)
        rel = s + "/" + slug
        if os.path.exists(f):
            cells.append(f'<a class="cell" href="{rel}?v={CACHE_BUST}" target="_blank"><img src="{rel}?v={CACHE_BUST}" alt="{s}" loading="lazy"></a>')
        else:
            cells.append('<div class="cell empty">в работе</div>')
    cards.append(f'<section class="row"><h2>{slug}</h2><div class="grid">{"".join(cells)}</div></section>')

html = f'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Акварель — набор</title>
<style>
 :root {{ color-scheme: dark; }} * {{ box-sizing: border-box; }}
 body {{ margin:0; background:#0f1115; color:#e8e8ee; font:15px/1.5 -apple-system,"Segoe UI",Roboto,Arial,sans-serif; }}
 header {{ padding:30px 26px 16px; border-bottom:1px solid #232733; }}
 h1 {{ margin:0 0 6px; font-size:23px; }}
 .sub {{ color:#98a0b3; margin:0; }}
 .badge {{ display:inline-block; margin-top:10px; padding:5px 12px; border-radius:20px; font-size:13px; font-weight:600;
          background:#12301f; border:1px solid #2f6b43; color:#9ff0bb; }}
 main {{ padding:22px 26px 70px; }}
 .row {{ margin-bottom:26px; }}
 .row h2 {{ font-size:14px; font-weight:600; color:#8e97ab; margin:0 0 8px; letter-spacing:.02em; }}
 .grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }}
 .cell {{ display:block; border-radius:10px; overflow:hidden; background:#161a22; border:1px solid #232733; }}
 .cell img {{ display:block; width:100%; height:auto; }}
 .empty {{ display:flex; align-items:center; justify-content:center; min-height:150px; color:#5c6478; font-size:13px; border-style:dashed; }}
 @media (max-width:760px) {{ .grid {{ grid-template-columns:repeat(2,1fr); }} }}
</style></head><body>
<header><h1>Акварель — классическая английская техника</h1>
<p class="sub">16 объектов × 4 сезона. Колонки: Зима · Весна · Лето · Осень</p>
<span class="badge">Готово: {have} из {TOTAL}</span>
<a class="badge" style="background:#221a2e;border-color:#5b4478;color:#d7c2ff" href="https://github.com/salievserge-design/seasons/blob/arena/2833b36f-seasons/downloads/akvarel/">📦 Скачать архивы (по сезонам)</a></header>
<main>{"".join(cards)}</main></body></html>'''
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
print(f"watercolor_out/index.html: готово {have}/{TOTAL}")
