# Verification for the static site.
# Serve first (from the repo root): python3 -m http.server 8765   then run: <venv>/bin/python _tools/verify.py
# Env: SHOTS=<dir> to choose where screenshots go (default: <tmp>/kz-shots, outside the repo).
import json, os, re, sys, pathlib, tempfile, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = os.environ.get("KZ_BASE", "http://localhost:8765")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SHOTS = pathlib.Path(os.environ.get("SHOTS") or (pathlib.Path(tempfile.gettempdir()) / "kz-shots"))
SHOTS.mkdir(parents=True, exist_ok=True)
PAGES = {"home": "/", "about": "/about/", "businesses": "/businesses/", "activities": "/activities/", "contact": "/contact/",
         "ar-home": "/ar/", "ar-about": "/ar/about/", "ar-businesses": "/ar/businesses/", "ar-activities": "/ar/activities/", "ar-contact": "/ar/contact/",
         "404": "/404.html"}
ACTS = [l.split("|") for l in (ROOT / "_tools" / "acts.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(ACTS) == 72
AR_RE = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
fails = []
def fail(m): fails.append(m); print("FAIL", m)

# Text subject to the language-purity check, minus the allowed exceptions (language link; EN contact legal block).
PURITY_JS = """(ar) => {
  const root = document.body.cloneNode(true);
  const drop = ar ? ['a.lang'] : ['a.lang', '[data-ar-legal]'];
  drop.forEach(s => root.querySelectorAll(s).forEach(e => e.remove()));
  root.querySelectorAll('script,style').forEach(e => e.remove());
  let t = root.textContent + ' ' + document.title + ' ' + (document.querySelector('meta[name=description]')?.content || '');
  document.querySelectorAll('img[alt],[aria-label]').forEach(e => { if (!e.closest('a.lang')) t += ' ' + (e.getAttribute('alt') || '') + ' ' + (e.getAttribute('aria-label') || ''); });
  return t;
}"""

# WCAG contrast of every visible text node against its composited background (>= 4.5:1).
CONTRAST_JS = """() => {
  const parse = s => { const m = s.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const over = (f, b) => [0, 1, 2].map(i => f[i] * f[3] + b[i] * (1 - f[3]));
  const lum = c => { const a = c.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; };
  const bgOf = el => { let layers = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c[3] > 0) { layers.push(c); if (c[3] === 1) break; } } let b = [255, 255, 255]; if (!layers.length || layers[layers.length - 1][3] < 1) { const hb = parse(getComputedStyle(document.documentElement).backgroundColor); if (hb) b = hb.slice(0, 3); } for (let i = layers.length - 1; i >= 0; i--) b = over(layers[i], b); return b; };
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (w.nextNode()) {
    const n = w.currentNode; if (!n.textContent.trim()) continue; const el = n.parentElement; if (seen.has(el)) continue; seen.add(el);
    if (el.closest('.vh,script,style,svg')) continue; const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    const bg = bgOf(el); const fg = parse(cs.color); if (!fg) continue; const f = over(fg, bg);
    const l1 = lum(f), l2 = lum(bg); const ratio = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05);
    if (ratio < 4.5) out.push([el.tagName + '.' + el.className, n.textContent.trim().slice(0, 40), Math.round(ratio * 100) / 100]);
  }
  return out;
}"""

titles, descs, links, externals = {}, {}, set(), set()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    for theme in ("light", "dark"):
        for w, h in ((390, 844), (1440, 900)):
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=theme)
            for name, path in PAGES.items():
                pg = ctx.new_page()
                reqs = []
                pg.on("request", lambda r: reqs.append(r.url))
                pg.on("pageerror", lambda e: fail(f"{name}@{w}/{theme}: JS error {e}"))
                pg.goto(BASE + path, wait_until="networkidle")
                tag = f"{name}@{w}/{theme}"
                ar = name.startswith("ar-")
                # scroll through so lazy images load, then back to top
                H = pg.evaluate("document.documentElement.scrollHeight")
                for y in range(0, H, 500):
                    pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(40)
                pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(250)
                pg.screenshot(path=str(SHOTS / f"{name}-{w}-{theme}.png"), full_page=True)
                sw, iw = pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                if sw > iw: fail(f"{tag}: horizontal overflow {sw}>{iw}")
                for u in reqs:
                    if not u.startswith(BASE + "/") and not u.startswith("data:"): fail(f"{tag}: external request {u}")
                if pg.evaluate("document.documentElement.getAttribute('data-theme')") != theme: fail(f"{tag}: data-theme != {theme}")
                # theme button: visible, >=44px, accessible name
                tb = pg.evaluate("(()=>{const e=document.querySelector('.themebtn');const r=e.getBoundingClientRect();return [r.width,r.height,r.right<=innerWidth&&r.left>=0&&r.width>0,e.getAttribute('aria-label'),e.getAttribute('aria-pressed')]})()")
                want = ("التبديل إلى الوضع الفاتح" if ar else "Switch to light mode") if theme == "dark" else ("التبديل إلى الوضع الداكن" if ar else "Switch to dark mode")
                if tb[0] < 44 or tb[1] < 44 or not tb[2]: fail(f"{tag}: theme button size/visibility {tb}")
                if tb[3] != want or tb[4] != ("true" if theme == "dark" else "false"): fail(f"{tag}: theme button label/pressed {tb[3:]}")
                # header wordmark: exactly one visible, the right one
                vis = pg.evaluate("[...document.querySelectorAll('.hdr .wm')].filter(i=>getComputedStyle(i).display!=='none').map(i=>i.src.split('/').pop())")
                if vis != [("kzarco-wordmark-white.svg" if theme == "dark" else "kzarco-wordmark-color.svg")]: fail(f"{tag}: header wordmark {vis}")
                for c in pg.evaluate(CONTRAST_JS): fail(f"{tag}: low contrast {c}")
                # logo tiles: dark in both themes, loaded, >=120px, width/height/alt present, right Casho logo per language
                for t in pg.evaluate("[...document.querySelectorAll('.ptile')].map(t=>{const i=t.querySelector('img');return [getComputedStyle(t).backgroundColor,i.naturalWidth,i.getBoundingClientRect().width,i.getAttribute('width'),i.getAttribute('height'),i.alt,i.getAttribute('src')]})"):
                    if t[0] != "rgb(11, 11, 15)": fail(f"{tag}: tile bg {t[0]}")
                    if t[1] == 0 or t[2] < 120 or not t[3] or not t[4] or not t[5]: fail(f"{tag}: logo img problem {t}")
                    if ar and t[6].endswith("casho-logo-dark.webp"): fail(f"{tag}: AR page uses EN Casho logo")
                    if not ar and "casho-logo-ar" in t[6]: fail(f"{tag}: EN page uses AR Casho logo")
                if w == 1440 and theme == "light":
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
                    elif not pg.evaluate("!!document.querySelector('meta[name=robots][content*=noindex]')"): fail("404 not noindex")
                    for j in pg.evaluate("[...document.querySelectorAll('script[type=\"application/ld+json\"]')].map(s=>s.textContent)"):
                        try:
                            json.loads(j)
                            if not ar and AR_RE.search(j): fail(f"{tag}: Arabic in EN JSON-LD")
                        except Exception as e: fail(f"{tag}: bad JSON-LD {e}")
                    # scripts: only /assets/theme.js, /assets/reveal.js, the inline theme snippet and JSON-LD
                    for s in pg.evaluate("[...document.querySelectorAll('script')].map(s=>[s.type,s.getAttribute('src'),s.textContent])"):
                        ok = s[0] == "application/ld+json" or s[1] in ("/assets/theme.js", "/assets/reveal.js") or (not s[1] and "kz-theme" in s[2])
                        if not ok: fail(f"{tag}: unexpected script {s}")
                    txt = pg.evaluate("document.body.innerText")
                    m = re.search(r"TODO|TBD|lorem|placeholder|\[|\]|XXX", txt, re.I)
                    if m: fail(f"{tag}: bad text {m.group(0)}")
                    if "CashO" in pg.content(): fail(f"{tag}: CashO")
                    if "info@mrsam.io" in pg.content(): fail(f"{tag}: old email")
                    for a in pg.evaluate("[...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href'))"):
                        if a.startswith("/"): links.add(a.split("#")[0])
                        elif a.startswith("http"): externals.add(a)
                        elif a.startswith("mailto:") and a != "mailto:support@kzarco.com": fail(f"{tag}: mailto {a}")
                    # language purity (404 is bilingual by design)
                    if name != "404":
                        t = pg.evaluate(PURITY_JS, ar)
                        if ar:
                            t2 = re.sub(r"KZARCO|Mrsam|Casho|[\w.+-]+@[\w-]+\.[\w.]+", " ", t)
                            m = re.findall(r"[A-Za-z]{2,}", t2)
                            if m: fail(f"{tag}: English text on AR page: {sorted(set(m))[:8]}")
                        else:
                            m = AR_RE.findall(t)
                            if m: fail(f"{tag}: Arabic text on EN page: {''.join(m)[:40]}")
                    if name in ("activities", "ar-activities"):
                        raw = pg.content(); txt = pg.evaluate("document.body.innerText")
                        found = re.findall(r"\b\d{6}\b", raw + txt)
                        if found: fail(f"{tag}: 6-digit codes present {found[:5]}")
                        if re.search(r"ISIC", raw, re.I): fail(f"{tag}: ISIC mentioned")
                        if pg.locator("table,td,th").count(): fail(f"{tag}: table still present")
                        got = pg.evaluate("[...document.querySelectorAll('ul.alist li')].map(l=>l.textContent.trim())")
                        exp = [a[2] if ar else a[3] for a in ACTS]
                        if got != exp: fail(f"{tag}: activity names differ from acts.txt ({len(got)} vs {len(exp)})")
                        else: print(f"{tag}: {len(got)} activity names equal to acts.txt ({'Arabic' if ar else 'English'}), no codes")
                        cols = {}
                        for ww in (390, 700, 1440):
                            pg.set_viewport_size({"width": ww, "height": 900})
                            cols[ww] = pg.evaluate("getComputedStyle(document.querySelector('ul.alist')).columnCount")
                        print(f"{tag}: list columns at 390/700/1440 = {cols}")
                        if cols != {390: "1", 700: "2", 1440: "3"}: fail(f"{tag}: list columns {cols}")
                    if name == "home":
                        pg.keyboard.press("Tab")
                        ok = pg.evaluate("(()=>{const e=document.activeElement;const r=e.getBoundingClientRect();return e.classList.contains('skip')&&r.top>=0&&r.bottom<=innerHeight&&r.width>0})()")
                        if not ok: fail("skip link not focused/visible after Tab")
                        else: print("skip link focused and visible")
                pg.close()
            ctx.close()

    # ---- theme behaviour: default follows the OS, toggle, persistence, keyboard, theme-color ----
    for path, ar in (("/", False), ("/ar/", True)):
        for pref in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 1440, "height": 900}, color_scheme=pref)
            pg = ctx.new_page(); pg.goto(BASE + path, wait_until="networkidle")
            dt = lambda: pg.evaluate("document.documentElement.getAttribute('data-theme')")
            other = "dark" if pref == "light" else "light"
            if dt() != pref: fail(f"theme default {path} pref={pref}: {dt()}")
            if pg.evaluate("localStorage.getItem('kz-theme')") is not None: fail("theme stored without a user choice")
            pg.click(".themebtn")
            if dt() != other or pg.evaluate("localStorage.getItem('kz-theme')") != other: fail(f"toggle {path} {pref}->{other} failed")
            bgc = pg.evaluate("getComputedStyle(document.body).backgroundColor")
            if bgc != ("rgb(11, 12, 16)" if other == "dark" else "rgb(255, 255, 255)"): fail(f"body bg after toggle: {bgc}")
            pg.reload(wait_until="networkidle")
            if dt() != other: fail(f"saved theme not applied after reload {path} {pref}")
            pg.goto(BASE + ("/ar/about/" if ar else "/about/"), wait_until="networkidle")
            if dt() != other: fail("saved theme not applied on another page")
            tc = pg.evaluate("[...document.querySelectorAll('meta[name=theme-color]')].map(m=>m.content)")
            if set(tc) != {"#0B0C10" if other == "dark" else "#0403FA"}: fail(f"theme-color {tc}")
            pg.focus(".themebtn"); pg.keyboard.press("Enter")
            if dt() != pref: fail("keyboard toggle failed")
            ctx.close()
        print(f"theme default/toggle/persistence/keyboard checked on {path}")
    # no-JS: the CSS alone must follow prefers-color-scheme. Screenshot with scripts disabled, read a pixel.
    for pref, want in (("dark", (11, 12, 16)), ("light", (255, 255, 255))):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme=pref, java_script_enabled=False)
        pg = ctx.new_page(); pg.goto(BASE + "/", wait_until="load")
        f = SHOTS / f"nojs-{pref}-390.png"; pg.screenshot(path=str(f))
        px = Image.open(f).convert("RGB").getpixel((5, 400))
        if px != want: fail(f"no-JS {pref} fallback pixel {px}")
        else: print(f"no-JS {pref} fallback OK (page background {px}, scripts disabled)")
        ctx.close()
    b.close()

for l in sorted(links):
    try: code = urllib.request.urlopen(BASE + l).status
    except urllib.error.HTTPError as e: code = e.code
    if code != 200: fail(f"link {l} -> {code}")
print("internal links checked:", len(links))
print("external links (manual glance):", sorted(externals))
print("FAILS:", len(fails)); sys.exit(1 if fails else 0)
