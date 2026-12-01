#!/usr/bin/env python3
"""
Генерирует seasons_output/index.html — галерею 15 фото × 4 сезона.

Файлы лежат по папкам сезонов: seasons_output/<Зима|Весна|Лето|Осень>/<slug>.jpg
В галерее для каждого фото показываются 4 сезона; отсутствующие помечаются «в очереди».
"""
import json
import os
import time

CACHE_BUST = str(int(time.time()))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "seasons_output")
SEASON_DIR = {"winter": "Зима", "spring": "Весна", "summer": "Лето", "autumn": "Осень"}

data = json.load(open(os.path.join(ROOT, "photos.json"), encoding="utf-8"))
seasons = data["seasons"]

cards, done, total = [], 0, 0
for p in data["photos"]:
    if p.get("skip"):
        continue
    cells = []
    for s in seasons:
        total += 1
        folder = SEASON_DIR[s["key"]]
        rel = f"{folder}/{p['slug']}.jpg"
        if os.path.exists(os.path.join(OUT, folder, p["slug"] + ".jpg")):
            done += 1
            cells.append(
                f'<figure class="cell"><a href="{rel}?v={CACHE_BUST}" target="_blank">'
                f'<img loading="lazy" src="{rel}?v={CACHE_BUST}" alt="{p["title"]} — {s["ru"]}"></a>'
                f'<figcaption>{s["emoji"]} {s["ru"]}</figcaption></figure>')
        else:
            cells.append(
                f'<figure class="cell pending"><div class="ph">{s["emoji"]}<br>{s["ru"]}'
                f'<br><small>в очереди</small></div></figure>')
    cards.append(f'''<section class="photo">
  <header><h2>{p["title"]}</h2><p class="note">Исходник: {p["source"]} · {p["note"]}</p></header>
  <div class="grid">{"".join(cells)}</div>
</section>''')

season_links = "".join(
    f'<a class="badge" href="{SEASON_DIR[s["key"]]}/">{s["emoji"]} {s["ru"]}</a>' for s in seasons)

html = f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Времена года · ИИ-обработка 4K</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:#0d1117; color:#e6edf3;
         font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif; }}
  header.top {{ padding:48px 24px 28px; text-align:center;
    background:radial-gradient(1200px 400px at 50% -100px,#1f3a5f 0%,#0d1117 70%); }}
  header.top h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:-.5px; }}
  header.top p {{ margin:0; color:#9aa7b4; font-size:15px; }}
  .stats {{ margin-top:18px; display:flex; gap:10px; justify-content:center; flex-wrap:wrap; }}
  .badge {{ background:#161b22; border:1px solid #26303a; border-radius:999px;
            padding:6px 14px; font-size:13px; color:#8ecae6; text-decoration:none; }}
  a.badge.dl {{ background:#12301f; border-color:#2f6b43; color:#9ff0bb; font-weight:600; }}
  a.badge.dl2 {{ background:#1b2438; border-color:#3d5580; color:#a9c8f5; font-weight:600; }}
  a.badge.dl2:hover {{ background:#243052; border-color:#4f6ea8; }}
  a.badge.gh {{ background:#221a2e; border-color:#5b4478; color:#d7c2ff; font-weight:600; }}
  a.badge.gh:hover {{ background:#2e2340; border-color:#7d5fa4; }}
  a.badge.dl:hover {{ background:#1a4630; border-color:#43a06a; }}
  a.badge:hover {{ border-color:#3d7ea6; color:#c8e9f7; }}
  main {{ max-width:1500px; margin:0 auto; padding:12px 20px 80px; }}
  .photo {{ margin:44px 0 0; }}
  .photo h2 {{ font-size:19px; margin:0 0 4px; font-weight:600; }}
  .note {{ margin:0 0 14px; color:#7d8996; font-size:13px; }}
  .grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; }}
  @media (max-width:1100px) {{ .grid {{ grid-template-columns:repeat(2,1fr); }} }}
  @media (max-width:600px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .cell {{ margin:0; background:#161b22; border:1px solid #222b35; border-radius:14px;
           overflow:hidden; transition:transform .18s ease, border-color .18s ease; }}
  .cell:hover {{ transform:translateY(-3px); border-color:#3d7ea6; }}
  .cell img {{ display:block; width:100%; height:auto; }}
  .cell figcaption {{ padding:9px 12px; font-size:13px; color:#b9c6d2; }}
  .pending .ph {{ aspect-ratio:3/2; display:flex; flex-direction:column; gap:6px;
                  align-items:center; justify-content:center; color:#5d6a77;
                  font-size:14px; text-align:center; }}
  .pending small {{ color:#465260; }}
  footer {{ text-align:center; color:#5d6a77; font-size:12px; padding:0 20px 40px; }}
</style>
</head>
<body>
<header class="top">
  <h1>Времена года · ИИ-обработка</h1>
  <p>15 фотографий трасс и развязок М-4 «Дон» → 4 сезона каждая, апскейл до 4K (3840 px)</p>
  <div class="stats">
    <span class="badge">Готово: {done} из {total}</span>
    <span class="badge">4K UHD</span>
    <a class="badge dl" href="seasons_4k.zip" download>⬇️ Скачать 4K (ZIP)</a>
    <a class="badge dl2" href="seasons_preview.zip" download>⬇️ Лёгкая версия 1920px (ZIP)</a>
    <a class="badge gh" href="https://github.com/salievserge-design/seasons/blob/arena/2833b36f-seasons/downloads/">📦 Архивы на GitHub (по сезонам)</a>
    {season_links}
  </div>
</header>
<main>
{"".join(cards)}
</main>
<footer>Кадры сгенерированы ИИ по исходным фотографиям · апскейл FSRCNN ×4 и цветокоррекция ·
файлы разложены по папкам сезонов</footer>
</body>
</html>'''

open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
print(f"index.html: готово {done}/{total}")
