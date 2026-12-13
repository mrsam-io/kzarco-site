# Verification for the static site. Serve first: python -m http.server 8765 (from the repo root), then run with the venv python.
import json, re, sys, pathlib, urllib.request, urllib.error
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8765"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SHOTS = pathlib.Path("/private/tmp/claude-501/s/397901571041/scratchpad/shots")
SHOTS.mkdir(parents=True, exist_ok=True)
PAGES = {"home": "/", "about": "/about/", "businesses": "/businesses/", "activities": "/activities/", "contact": "/contact/",
         "ar-home": "/ar/", "ar-about": "/ar/about/", "ar-businesses": "/ar/businesses/", "ar-activities": "/ar/activities/", "ar-contact": "/ar/contact/",
         "404": "/404.html"}
CODES = """
582001 620113 631113 620111 620102 620112 620101 620108 620106 721002 582002 581104 581105 854955 
591102 479950 461021 479940 731013 620212 620213 620216 620104 620214 620217 631125 631121 475250 
475240 475286 475210 475940 477325 477315 477383 477386 475230 475281 474130 474140 474153 474110 
475921 475923 474210 474220 474120 477342 453011 473020 453020 453031 477111 477112 477113 477114 
477116 477140 477130 477152 476123 476110 476122 181100 821902 821903 181210 581101 477351 477352 
477357 477353 """.split()
assert len(CODES) == 72 and len(set(CODES)) == 72
fails, externals = [], set()
def fail(m): fails.append(m); print("FAIL", m)

titles, descs, links = {}, {}, set()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    for w, h in ((390, 844), (1440, 900)):
        ctx = b.new_context(viewport={"width": w, "height": h})
        for name, path in PAGES.items():
            pg = ctx.new_page()
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url))
            pg.goto(BASE + path, wait_until="networkidle")
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(SHOTS / f"{name}-{w}.png"), full_page=True)
            tag = f"{name}@{w}"
            sw, iw = pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
            if sw > iw: fail(f"{tag}: horizontal overflow {sw}>{iw}")
            for u in reqs:
                if not u.startswith(BASE + "/") and not u.startswith("data:"): fail(f"{tag}: external request {u}")
            if w == 1440:
                ar = name.startswith("ar-")
                lang, d = pg.evaluate("[document.documentElement.lang, document.documentElement.dir]")
                if (lang, d) != (("ar", "rtl") if ar else ("en", "ltr")): fail(f"{tag}: lang/dir {lang}/{d}")
                if pg.locator("h1").count() != 1 and name != "404": fail(f"{tag}: h1 count {pg.locator('h1').count()}")
                t = pg.title(); dsc = pg.evaluate("document.querySelector('meta[name=description]')?.content")
                if t in titles.values(): fail(f"{tag}: duplicate title")
                if dsc in descs.values(): fail(f"{tag}: duplicate description")
                titles[name], descs[name] = t, dsc
                if name != "404":
                    if not pg.evaluate("!!document.querySelector('link[rel=canonical]')"): fail(f"{tag}: no canonical")
                    if pg.evaluate("document.querySelectorAll('link[rel=alternate][hreflang]').length") != 3: fail(f"{tag}: hreflang != 3")
                else:
                    if not pg.evaluate("!!document.querySelector('meta[name=robots][content*=noindex]')"): fail("404 not noindex")
                for j in pg.evaluate("[...document.querySelectorAll('script[type=\"application/ld+json\"]')].map(s=>s.textContent)"):
                    try: json.loads(j)
                    except Exception as e: fail(f"{tag}: bad JSON-LD {e}")
                if pg.evaluate("document.querySelectorAll('script:not([type=\"application/ld+json\"])').length"): fail(f"{tag}: has script")
                txt = pg.evaluate("document.body.innerText")
                m = re.search(r"TODO|TBD|lorem|placeholder|\[|\]|XXX", txt, re.I)
                if m: fail(f"{tag}: bad text {m.group(0)}")
                for a in pg.evaluate("[...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href'))"):
                    if a.startswith("/"): links.add(a.split("#")[0])
                    elif a.startswith("http"): externals.add(a)
                if name in ("activities", "ar-activities"):
                    got = [re.findall(r"\b\d{6}\b", c)[0] for c in pg.evaluate("[...document.querySelectorAll('td.code')].map(t=>t.textContent)") if re.findall(r"\b\d{6}\b", c)]
                    allcodes = [x for c in pg.evaluate("[...document.querySelectorAll('td')].map(t=>t.textContent)") for x in re.findall(r"\b\d{6}\b", c)]
                    if sorted(allcodes) != sorted(CODES) or allcodes != CODES: fail(f"{tag}: codes mismatch ({len(allcodes)})")
                    if len(set(allcodes)) != len(allcodes): fail(f"{tag}: duplicate codes")
                    print(f"{tag}: {len(allcodes)} codes, equal to plan list: {allcodes == CODES}")
                if name == "home":
                    pg.keyboard.press("Tab")
                    ok = pg.evaluate("(()=>{const e=document.activeElement;const r=e.getBoundingClientRect();return e.classList.contains('skip')&&r.top>=0&&r.bottom<=innerHeight&&r.width>0})()")
                    if not ok: fail("skip link not focused/visible after Tab")
                    else: print("skip link focused and visible")
            pg.close()
        ctx.close()
    b.close()

for l in sorted(links):
    try:
        r = urllib.request.urlopen(BASE + l); code = r.status
    except urllib.error.HTTPError as e: code = e.code
    if code != 200: fail(f"link {l} -> {code}")
print("internal links checked:", len(links))
print("external links (manual glance):", sorted(externals))
print("FAILS:", len(fails)); sys.exit(1 if fails else 0)
