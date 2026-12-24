"""Get freely licensed driver photos from Wikimedia Commons (run once; safe to run again).

Drivers are matched to Wikidata by birth date AND surname, so a photo is not given to a namesake.
Creates:  docs/drivers/*.jpg, docs/photos.js, docs/credits.html
"""
import html
import io
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from PIL import Image, ImageOps

DOCS = Path(__file__).parent / "docs"
PHOTOS = DOCS / "drivers"
FREE = re.compile(r"(CC BY( |-SA )|CC0|Public domain|Attribution|No restrictions|OGL)", re.I)


def get(url, params=None):
    """Download a URL. Wait and try again if the server says we are too fast."""
    body = urllib.parse.urlencode(params).encode() if params else None
    for wait in (3, 8, 15, 0):
        try:
            request = urllib.request.Request(url, body, {"User-Agent": "driver-photo-script/1.0"})
            return urllib.request.urlopen(request, timeout=40).read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or not wait:
                raise
            time.sleep(wait)


def words(name):
    """'Sergio Pérez' -> {'sergio', 'perez'}"""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return set(re.findall(r"[a-z]{3,}", plain))


def plain_text(value):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", value)).split())


# ---------- 1. Find a photo for each driver ----------
drivers = pd.read_csv(DOCS.parent / "data" / "drivers.csv")
dates = " ".join(f'"{d}T00:00:00Z"^^xsd:dateTime' for d in drivers["date_of_birth"].unique())
query = f"""SELECT ?born ?name ?image WHERE {{
  VALUES ?born {{ {dates} }}
  ?person wdt:P569 ?born; wdt:P106 ?job; wdt:P18 ?image; rdfs:label ?name.
  VALUES ?job {{ wd:Q10841764 wd:Q10349745 wd:Q378622 }}
  FILTER(LANG(?name) IN ("en", "mul")) }}"""
people = json.loads(get("https://query.wikidata.org/sparql", {"query": query, "format": "json"}))

by_date = {}
for row in people["results"]["bindings"]:
    file = urllib.parse.unquote(row["image"]["value"].rsplit("/", 1)[1]).replace("_", " ")
    by_date.setdefault(row["born"]["value"][:10], []).append((words(row["name"]["value"]), file))

# Checked by hand: the automatic match misses these two race winners.
files = {
    "juan-pablo-montoya": "Juan Pablo Montoya at 2021 Indianapolis 500 (51222252077) (cropped).jpg",
    "lee-wallard": "Leewallard.jpg",
}
for driver in drivers.itertuples():
    surname = words(driver.driver_name.replace("Jr.", "").split(maxsplit=1)[-1])
    for name, file in by_date.get(driver.date_of_birth, []):
        if surname & name:
            files[driver.driver_id] = file
            break
print(f"{len(files)} of {len(drivers)} drivers have a photo on Wikidata")

# ---------- 2. Read the licence and author, 50 photos per request ----------
info = {}
titles = sorted({"File:" + f for f in files.values()})
for i in range(0, len(titles), 50):
    reply = json.loads(get("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "titles": "|".join(titles[i:i + 50]),
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 330,
        "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl"}))
    for page in reply["query"]["pages"].values():
        if "imageinfo" in page:
            info[page["title"][5:]] = page["imageinfo"][0]

# ---------- 3. Download a small square picture of each ----------
PHOTOS.mkdir(exist_ok=True)


def save(item):
    driver_id, file = item
    details = info.get(file)
    if not details:
        return None
    meta = {k: plain_text(str(v["value"])) for k, v in details["extmetadata"].items()}
    licence = meta.get("LicenseShortName", "")
    if not FREE.match(licence):
        return None
    target = PHOTOS / f"{driver_id}.jpg"
    if not target.exists():
        try:
            image = Image.open(io.BytesIO(get(details["thumburl"]))).convert("RGB")
        except Exception as error:
            print("skipped", driver_id, error)
            return None
        # Faces are usually near the top of a portrait, so crop from there.
        ImageOps.fit(image, (160, 160), centering=(0.5, 0.12)).save(target, quality=78, optimize=True)
    return driver_id, meta.get("Artist", "Unknown")[:90] or "Unknown", licence, meta.get("LicenseUrl", ""), details["descriptionurl"]


with ThreadPoolExecutor(4) as pool:
    saved = [row for row in pool.map(save, files.items()) if row]

# ---------- 4. Save the list for the page, and the credits the licences ask for ----------
names = drivers.set_index("driver_id")["driver_name"]
(DOCS / "photos.js").write_text(
    "const PHOTOS = " + json.dumps({names[row[0]]: row[0] for row in saved}, ensure_ascii=False,
                                   separators=(",", ":")) + ";\n", encoding="utf-8")


def link(url, text):
    text = html.escape(text)
    return f'<a href="{html.escape(url)}">{text}</a>' if url.startswith(("http://", "https://")) else text


rows = "\n".join(
    f'<tr><th class="text">{html.escape(names[d])}</th><td class="text teams">{link(page, artist)}</td>'
    f'<td class="text">{link(url, licence)}</td></tr>'
    for d, artist, licence, url, page in sorted(saved, key=lambda row: names[row[0]]))
(DOCS / "credits.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Driver photo credits</title><link rel="stylesheet" href="style.css"></head>
<body><main class="wrap"><p><a href="index.html">Back to the dashboard</a></p><h2>Driver photo credits</h2>
<p class="note">Photos are from Wikimedia Commons, resized and cropped. Each photo keeps its own licence.</p>
<div class="scroll"><table><thead><tr><th class="text">Driver</th><th class="text">Photographer or source</th><th class="text">Licence</th></tr></thead>
<tbody>
{rows}
</tbody></table></div></main></body></html>
""", encoding="utf-8")
print(f"Saved {len(saved)} photos and docs/credits.html")
