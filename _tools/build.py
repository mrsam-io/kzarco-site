#!/usr/bin/env python3
# Generates the static KZARCO site. Run from anywhere: python3 _tools/build.py (writes into the repo root).
import json, html, pathlib, re

OUT = pathlib.Path(__file__).resolve().parent.parent
GEN = pathlib.Path(__file__).resolve().parent
BASE = "https://kzarco.com"
BUILD_DATE = "2026-12-13"
EMAIL = "support@kzarco.com"
E = lambda s: html.escape(s, quote=True)

ARNAME = "شركة الخزينة الريادية لتقنية المعلومات (شخص واحد)"
ENNAME = "Al Khazina Al Riyadiyah Information Technology Company (One-Person)"

# Inline snippet: runs before the stylesheet so the right theme is set before first paint.
THEME_INLINE = ("(function(){var d=document.documentElement,t;try{t=localStorage.getItem('kz-theme')}catch(e){}"
                "if(t!=='light'&&t!=='dark')t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';"
                "d.setAttribute('data-theme',t);d.classList.add('js')})();")

# ---------- sectors (names + one-sentence descriptions) and activities (names only are published) ----------
SECTORS = [
    ("R", "registered", "Technology & AI", "التقنية والذكاء الاصطناعي",
     "Ready-made software publishing, artificial intelligence and big data technologies.",
     "النشر البرمجي الجاهز وتقنيات الذكاء الاصطناعي والبيانات الضخمة."),
    ("P1", "software-ai", "Software, AI & digital content", "البرمجيات والذكاء الاصطناعي والمحتوى الرقمي",
     "Application and software development, emerging technologies, and digital publishing and media.",
     "تطوير التطبيقات والبرمجيات، والتقنيات الناشئة، والنشر والمحتوى الرقمي."),
    ("P2", "marketplace", "Marketplace (Casho)", "السوق الإلكتروني (كاشو)",
     "Activities that support online selling, auctions and brokerage on a marketplace platform.",
     "أنشطة تدعم البيع الإلكتروني والمزادات والوساطة عبر منصة سوق."),
    ("P3", "tech-services", "Technology services", "الخدمات التقنية",
     "Consultancy, support, design, security and infrastructure services for technology users.",
     "خدمات الاستشارات والدعم والتصميم والأمن والبنية التحتية في المجال التقني."),
    ("P4", "building-supplies", "Electrical, plumbing & building supplies", "الأدوات الكهربائية والصحية ومواد البناء",
     "Retail of electrical, sanitary and building materials and related equipment.",
     "البيع بالتجزئة للأدوات الكهربائية والصحية ومواد البناء والمعدات المرتبطة بها."),
    ("P5", "electronics", "Electronics & appliances", "الأجهزة الإلكترونية والكهربائية",
     "Retail of phones, computers, home electronics and their accessories and spare parts.",
     "البيع بالتجزئة للهواتف والحواسيب والأجهزة المنزلية الإلكترونية وملحقاتها وقطع غيارها."),
    ("P6", "automotive", "Automotive parts & oils", "قطع غيار السيارات والزيوت",
     "Sale of vehicle parts, tyres, batteries, oils and lubricants.",
     "بيع قطع غيار المركبات والإطارات والبطاريات والزيوت والتشحيم."),
    ("P7", "clothing", "Clothing & footwear", "الملابس والأحذية",
     "Retail of clothing, footwear, bags and accessories.",
     "البيع بالتجزئة للملابس والأحذية والحقائب والإكسسوارات."),
    ("P8", "stationery", "Stationery & books", "القرطاسية والكتب",
     "Retail of stationery, office supplies, books and art materials.",
     "البيع بالتجزئة للقرطاسية والأدوات المكتبية والكتب وأدوات الرسم."),
    ("P9", "printing", "Printing & publishing", "الطباعة والنشر",
     "Printing, copying, binding and the publishing of printed books and maps.",
     "الطباعة والنسخ والتجليد ونشر الكتب والخرائط المطبوعة."),
    ("P10", "nursery", "Plants & nursery", "المشتل والنباتات",
     "Retail of plants, flowers, seeds and garden supplies.",
     "بيع النباتات والزهور والبذور ومستلزمات الحدائق."),
]
# acts.txt rows: group|row number|arabic|english (no classification codes are stored or published).
ACTS = [l.split("|") for l in (GEN / "acts.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(ACTS) == 72 and len({a[1] for a in ACTS}) == 72

PAGES = [("home", "/", "/ar/"), ("about", "/about/", "/ar/about/"), ("businesses", "/businesses/", "/ar/businesses/"),
         ("activities", "/activities/", "/ar/activities/"), ("contact", "/contact/", "/ar/contact/")]
NAV = {"en": ["Home", "About", "Our businesses", "Activities", "Contact"],
       "ar": ["الرئيسية", "من نحن", "أعمالنا", "الأنشطة", "تواصل معنا"]}

SUN = '<svg class="ti ti-sun" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>'
MOON = '<svg class="ti ti-moon" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'

# ---------- line icons: 24px grid, stroke/caps/joins set in CSS; a page's sprite holds only the icons it uses ----------
ICONS = {
    "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
    "chip": "M6 6h12v12H6zM10 10h4v4h-4zM9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4",
    "database": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "store": "M3 9l2-5h14l2 5zM5 9v11h14V9M10 20v-6h4v6",
    "bag": "M5 8h14l1 13H4zM9 8V6a3 3 0 0 1 6 0v2",
    "tools": "M13 3l8 8-3 3-8-8zM12 9l-8 8v3h3l8-8",
    "plug": "M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0zM12 17v5",
    "pipe": "M3 5h16v16M3 11h10v10M3 3v10M11 21h10",
    "device": "M7 2h10v20H7zM11 18h2",
    "wheel": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 3v6M12 15v6M3 12h6M15 12h6",
    "shirt": "M9 3L3 6l2 4 3-1v12h8V9l3 1 2-4-6-3c0 1.5-1.5 3-3 3S9 4.5 9 3z",
    "book": "M3 4h7a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H3zM21 4h-7a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h7z",
    "printer": "M6 9V3h12v6M6 18H3V9h18v9h-3M6 14h12v7H6z",
    "leaf": "M5 19C5 10 11 4 20 4c0 9-5 15-15 15zM5 19l8-8",
    "box": "M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10",
    "link": "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
    "arrow": "M7 17L17 7M8 7h9v9",
    "seal": "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM12 6a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM11 9.5h3l-1.5 5h-3z",
}
# The brand slash (K parallelogram, ~48 degrees) as a reusable symbol for the decorative line art.
SLASH_SYM = '<symbol id="s-slash" viewBox="0 0 424 237" overflow="visible"><path d="M213.8 0h209.7L193.6 237H0z" vector-effect="non-scaling-stroke"/></symbol>'
SEC_ICON = {"R": "chip", "P1": "code", "P2": "bag", "P3": "database", "P4": "plug", "P5": "device", "P6": "wheel",
            "P7": "shirt", "P8": "book", "P9": "printer", "P10": "leaf"}


def ic(name, cls="ic"):
    return f'<svg class="{cls}" width="24" height="24" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


def ib(name):
    return f'<span class="ib">{ic(name)}</span>'


def sprite(body):
    used = sorted(set(re.findall(r'href="#i-([a-z]+)"', body)))
    syms = "".join(f'<symbol id="i-{n}" viewBox="0 0 24 24"><path d="{ICONS[n]}"/></symbol>' for n in used)
    if 'href="#s-slash"' in body:
        syms += SLASH_SYM
    return f'<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">{syms}</svg>' if syms else ""


def art(kind):
    """Decorative line art (inline SVG, aria-hidden). `hero` is the composed graphic; the others are single slashes."""
    u = lambda cls, x, y, w: f'<use class="{cls}" href="#s-slash" x="{x}" y="{y}" width="{w}" height="{round(w * 237 / 424)}"/>'
    if kind == "hero":
        return ('<svg class="hart" viewBox="0 0 600 520" aria-hidden="true" focusable="false">'
                + u("a-fill", 210, 30, 380) + u("a-line", 150, 120, 380) + u("a-solid", 372, 300, 150) + u("a-dash", 40, 250, 300)
                + '<path class="a-route" d="M40 460L150 332L322 332L408 190L530 120"/>'
                + '<path class="a-mark" d="M96 72v16M88 80h16M508 436v16M500 444h16M300 470v10M295 475h10"/>'
                + '<circle class="a-ring" cx="408" cy="190" r="16"/>'
                + ''.join(f'<circle class="a-node" cx="{x}" cy="{y}" r="5"/>' for x, y in ((40, 460), (150, 332), (322, 332), (408, 190), (530, 120)))
                + '<circle class="a-dot" cx="408" cy="190" r="5"/></svg>')
    if kind == "phead":
        return f'<svg class="art art--ph" viewBox="0 0 424 237" aria-hidden="true" focusable="false">{u("a-line", 0, 0, 424)}</svg>'
    return f'<svg class="art art--cta" viewBox="0 0 424 237" aria-hidden="true" focusable="false">{u("a-line", 0, 0, 424)}</svg>'


def head(L, key, title, desc, path_en, path_ar, ld=None, noindex=False, og_alt=None):
    ar = L == "ar"
    url = BASE + (path_ar if ar else path_en)
    h = ['<!DOCTYPE html>', f'<html lang="{L}" dir="{"rtl" if ar else "ltr"}">', '<head>', '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         f'<title>{E(title)}</title>', f'<meta name="description" content="{E(desc)}">']
    if not noindex:
        h += [f'<link rel="canonical" href="{url}">',
              f'<link rel="alternate" hreflang="en" href="{BASE}{path_en}">',
              f'<link rel="alternate" hreflang="ar" href="{BASE}{path_ar}">',
              f'<link rel="alternate" hreflang="x-default" href="{BASE}{path_en}">',
              '<meta name="robots" content="index,follow">']
        alt = og_alt or ("KZARCO، الخزينة الريادية" if ar else "KZARCO, Al Khazina Al Riyadiyah")
        h += ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="KZARCO">',
              f'<meta property="og:title" content="{E(title)}">', f'<meta property="og:description" content="{E(desc)}">',
              f'<meta property="og:url" content="{url}">', f'<meta property="og:image" content="{BASE}/assets/img/og.png">',
              '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
              f'<meta property="og:image:alt" content="{E(alt)}">',
              f'<meta property="og:locale" content="{"ar_SA" if ar else "en_US"}">',
              f'<meta property="og:locale:alternate" content="{"en_US" if ar else "ar_SA"}">',
              '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{E(title)}">',
              f'<meta name="twitter:description" content="{E(desc)}">', f'<meta name="twitter:image" content="{BASE}/assets/img/og.png">']
    else:
        h.append('<meta name="robots" content="noindex">')
    h += ['<link rel="icon" href="/favicon.svg" type="image/svg+xml">', '<link rel="icon" href="/favicon.ico" sizes="48x48">',
          '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">', '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
          '<link rel="manifest" href="/site.webmanifest">',
          '<meta name="theme-color" content="#0403FA" media="(prefers-color-scheme: light)">',
          '<meta name="theme-color" content="#0B0C10" media="(prefers-color-scheme: dark)">',
          '<link rel="preload" href="/assets/fonts/kumbh-sans.woff2" as="font" type="font/woff2" crossorigin>']
    if ar:
        h.append('<link rel="preload" href="/assets/fonts/readex-pro.woff2" as="font" type="font/woff2" crossorigin>')
    h.append(f'<script>{THEME_INLINE}</script>')
    h.append('<link rel="stylesheet" href="/assets/css/site.css">')
    h.append('<script src="/assets/theme.js" defer></script>')
    h.append('<script src="/assets/reveal.js" defer></script>')
    if ld:
        h.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + '</script>')
    h.append('</head>')
    return "\n".join(h)


def header(L, key, other_url):
    ar = L == "ar"
    home = "/ar/" if ar else "/"
    links = "".join(f'<a href="{pa if ar else pe}"{" aria-current=\"page\"" if k == key else ""}>{label}</a>'
                    for (k, pe, pa), label in zip(PAGES, NAV[L]))
    lang = ('<a class="lang" href="%s" hreflang="en" lang="en">English</a>' % other_url) if ar else \
           ('<a class="lang" href="%s" hreflang="ar" lang="ar">العربية</a>' % other_url)
    skip = "تخطَّ إلى المحتوى" if ar else "Skip to content"
    menu = "القائمة" if ar else "Menu"
    navl = "التنقل الرئيسي" if ar else "Main"
    tl = "التبديل إلى الوضع الداكن" if ar else "Switch to dark mode"
    return f'''<body>
<a class="skip" href="#main">{skip}</a>
<header class="hdr"><div class="wrap hdr__in">
<a class="logo" href="{home}"><img class="wm wm--l" src="/assets/img/kzarco-wordmark-color.svg" width="144" height="25" alt="KZARCO"><img class="wm wm--d" src="/assets/img/kzarco-wordmark-white.svg" width="144" height="25" alt="KZARCO"></a>
<nav class="nav-d" aria-label="{navl}">{links}</nav>
<details class="menu"><summary><span class="vh">{menu}</span></summary><nav aria-label="{navl}">{links}</nav></details>
<button class="themebtn" type="button" aria-pressed="false" aria-label="{tl}">{SUN}{MOON}</button>
{lang}
</div></header>'''


def footer(L):
    ar = L == "ar"
    T = lambda e, a: a if ar else e
    links = "".join(f'<li><a href="{pa if ar else pe}">{label}</a></li>' for (k, pe, pa), label in zip(PAGES, NAV[L]))
    if ar:
        desc = "شركة الخزينة الريادية (KZARCO)، شركة سعودية في التقنية والتجارة."
        legal = f'<p>{ARNAME}</p><p>السجل التجاري 4030528659 · المملكة العربية السعودية · <span dir="ltr">© 2026</span></p>'
    else:
        desc = "Al Khazina Al Riyadiyah (KZARCO), a Saudi company in technology and trade."
        legal = f'<p>{ENNAME}</p><p>Commercial Registration (CR) 4030528659 · Saudi Arabia · © 2026</p>'
    return f'''<footer class="ftr"><div class="wrap">
<div class="ftr__top"><div class="ftr__brand"><img src="/assets/img/kzarco-wordmark-white.svg" width="160" height="28" alt="KZARCO" loading="lazy"><p>{desc}</p></div>
<nav class="ftr__col" aria-label="{T("Sitemap", "خريطة الموقع")}"><p class="ftr__h">{T("Sitemap", "خريطة الموقع")}</p><ul>{links}</ul></nav>
<div class="ftr__col"><p class="ftr__h">{T("Contact", "تواصل معنا")}</p><p><a href="mailto:{EMAIL}" dir="ltr">{EMAIL}</a></p></div></div>
<div class="ftr__legal">{legal}</div>
</div></footer>
</body>
</html>
'''


def write(path, text):
    p = OUT / path.lstrip("/")
    if path.endswith("/"):
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def page(L, key, title, desc, main, ld=None):
    pe, pa = [(e, a) for k, e, a in PAGES if k == key][0]
    other = pe if L == "ar" else pa
    hdr = header(L, key, other)
    body = hdr + "\n<main id=\"main\">\n" + main + "\n</main>\n" + footer(L)
    write(pa if L == "ar" else pe, head(L, key, title, desc, pe, pa, ld) + "\n" + hdr.replace("<body>\n", "<body>\n" + sprite(body) + "\n", 1)
          + "\n<main id=\"main\">\n" + main + "\n</main>\n" + footer(L))


def phead(L, eyebrow, h1, lead):
    ar = L == "ar"
    crumb = (f'<nav class="eyebrow crumb" aria-label="{"مسار التنقل" if ar else "Breadcrumb"}"><a href="{"/ar/" if ar else "/"}">{NAV[L][0]}</a>'
             f'<span aria-current="page">{eyebrow}</span></nav>')
    return (f'<section class="phead">{art("phead")}<div class="wrap"><div class="phead__t">{crumb}'
            f'<h1>{h1}</h1><p class="lead">{lead}</p></div></div></section>')


def sec(h2, intro="", body="", sid="", raw=""):
    """Section: h2 on the left, `intro` (plain text) or `raw` (html) on the right, optional full-width `body` below."""
    ida = f' id="{sid}"' if sid else ""
    right = raw or (f"<p>{intro}</p>" if intro else "")
    right = f'<div class="sec__b">{right}</div>' if right else ""
    return f'<section class="sec"{ida}><div class="wrap"><div class="in"><div class="sh"><h2>{h2}</h2>{right}</div>{body}</div></div></section>'


def cards(items, cls=""):
    return f'<div class="cards {cls}">' + "".join(f'<div class="card rv">{c}</div>' for c in items) + "</div>"


def pillars(items, cls=""):
    """Numbered short statements: items = [(title, text)]."""
    return (f'<ol class="pillars {cls}">' + "".join(
        f'<li class="rv"><span class="n">{i:02d}</span><h3>{t}</h3><p>{d}</p></li>' for i, (t, d) in enumerate(items, 1)) + "</ol>")


def plain(items, icons=None):
    if icons:
        return '<ul class="plain plain--ic">' + "".join(f'<li>{ib(n)}<span>{i}</span></li>' for i, n in zip(items, icons)) + "</ul>"
    return '<ul class="plain">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def logo_tile(kind, ar, lazy=True):
    """Dark logo tile for the owner's own logos (white lettering, never recoloured)."""
    lz = ' loading="lazy" decoding="async"' if lazy else ""
    if kind == "mrsam":
        img = f'<img class="pm" src="/assets/img/mrsam-logo.svg" width="500" height="200" alt="{"شعار مرسام" if ar else "Mrsam logo"}"{lz}>'
    elif ar:
        img = f'<img class="pc" src="/assets/img/casho-logo-ar-dark.webp" width="305" height="120" alt="شعار كاشو"{lz}>'
    else:
        img = f'<img class="pc" src="/assets/img/casho-logo-dark.webp" width="395" height="120" alt="Casho logo"{lz}>'
    return f'<div class="ptile">{img}</div>'


# ================= content shared by several pages =================
VISION = ("To be a leading Saudi company in technology, import and trade, and in time a publicly listed one.",
          "أن نكون شركة سعودية رائدة في التقنية والاستيراد والتجارة، وأن نصبح مع الوقت شركة مدرجة في السوق المالية.")
MISSION = ("To build technology products, and to import and trade in the goods people need, with the discipline of a classic trading house and the speed of a technology company.",
           "أن نبني منتجات تقنية، ونستورد السلع التي يحتاجها الناس ونتاجر بها، بانضباط بيوت التجارة العريقة وسرعة شركات التقنية.")
VALUES = [("Integrity", "We are honest in what we say and what we do, and we keep our commitments.",
           "النزاهة", "نصدق في أقوالنا وأعمالنا، ونفي بما نلتزم به."),
          ("Excellence", "We care about the quality of every product, every page and every detail.",
           "الإتقان", "نعتني بجودة كل منتج وكل صفحة وكل تفصيل، ونسعى إلى الأفضل فيما نقدّمه."),
          ("Innovation", "We use new technology, including AI, to solve real problems in practical ways.",
           "الابتكار", "نوظّف التقنيات الحديثة، ومنها الذكاء الاصطناعي، لحل مشكلات حقيقية بطرق عملية."),
          ("Responsibility", "We take responsibility for our products, for the trust of our users and for the way we handle data.",
           "المسؤولية", "نتحمّل مسؤولية منتجاتنا وثقة مستخدمينا وطريقة تعاملنا مع البيانات."),
          ("Partnership", "We work with customers, sellers and partners on the basis of mutual respect and shared benefit.",
           "الشراكة", "نعمل مع العملاء والبائعين والشركاء على أساس الاحترام المتبادل والمنفعة المشتركة.")]
APPROACH = [("Build our own products", "We design, build and run our own products. Owning the whole journey, from the first idea to daily use, lets us care for every detail and answer for the result.",
             "نبني منتجاتنا بأنفسنا", "نصمّم منتجاتنا ونبنيها وندير تشغيلها بأنفسنا. وتولّينا الرحلة كاملة، من أول فكرة إلى الاستخدام اليومي، يتيح لنا العناية بكل تفصيل والمسؤولية عن النتيجة."),
            ("Arabic and English together", "Our products and documents are written for both languages from the start. Arabic is a first language in our products, not a translation added later.",
             "العربية والإنجليزية معًا", "نكتب منتجاتنا ووثائقنا باللغتين منذ البداية. فالعربية في منتجاتنا لغة أصيلة، وليست ترجمة تُضاف لاحقًا."),
            ("Safe by design", "We consider safety, privacy and trust while a product is being designed, and not only after it is released.",
             "الأمان من التصميم", "ننظر في الأمان والخصوصية والثقة أثناء تصميم المنتج، وليس بعد إطلاقه فقط."),
            ("Long-term thinking", "We prefer steady growth and lasting products to quick results. We would rather build what people can rely on over time.",
             "نظرة بعيدة المدى", "نفضّل النمو الثابت والمنتجات الدائمة على النتائج السريعة، ونريد أن نبني ما يمكن للناس الاعتماد عليه مع مرور الوقت.")]


# ================= pages =================
def build_home(L):
    ar = L == "ar"
    T = lambda e, a: a if ar else e
    pre = "/ar" if ar else ""
    title = T("KZARCO | Al Khazina Al Riyadiyah", "الخزينة الريادية | KZARCO")
    desc = T("Al Khazina Al Riyadiyah (KZARCO) is a Saudi company in technology and trade. Its products include Mrsam, an AI lab, and Casho, a live-commerce marketplace app.",
             "شركة الخزينة الريادية (KZARCO) شركة سعودية في التقنية والتجارة. من منتجاتها مرسام، مختبر الذكاء الاصطناعي، وكاشو، تطبيق سوق للتجارة بالبث المباشر.")
    hero = f'''<section class="hero">{art("hero")}<div class="wrap"><p class="eyebrow">{T("Al Khazina Al Riyadiyah · KZARCO", "شركة الخزينة الريادية · KZARCO")}</p>
<h1 class="display">{T("Technology for modern commerce.", "تقنية لتجارة عصرية.")}</h1>
<p class="lead">{T("Al Khazina Al Riyadiyah is a Saudi company that combines technology and trade. Its products include Mrsam, an AI lab and software company, and Casho, a marketplace app for Saudi Arabia. Its planned trading activities cover many sectors, subject to approval.", "شركة الخزينة الريادية شركة سعودية تجمع بين التقنية والتجارة. من منتجاتها مرسام، مختبر للذكاء الاصطناعي وشركة برمجيات، وكاشو، تطبيق سوق للمملكة العربية السعودية. وتغطي أنشطتها التجارية المخطط لها قطاعات عديدة، رهنًا بالموافقة.")}</p>
<p class="btns"><a class="btn btn--primary" href="{pre}/businesses/">{T("Our businesses", "أعمالنا")}</a><a class="btn" href="{pre}/contact/">{T("Contact us", "تواصل معنا")}</a></p></div></section>'''

    fl = [(T("Commercial Registration", "السجل التجاري"), '<span class="num" dir="ltr">4030528659</span>' + ic("seal", "ic seal")),
          (T("Legal form", "الشكل القانوني"), T("One-person company", "شركة شخص واحد")),
          (T("Headquartered in", "المقر الرئيسي"), T("Saudi Arabia", "المملكة العربية السعودية")),
          (T("Registered sector", "القطاع المقيد"), T("Information technology", "تقنية المعلومات"))]
    facts = ('<section class="facts"><div class="wrap"><dl class="facts__g">'
             + "".join(f'<div class="rv"><dt>{a}</dt><dd>{b}</dd></div>' for a, b in fl) + '</dl></div></section>')

    vm = (f'<section class="vm"><div class="wrap"><div class="vm__g">'
          f'<div><h2 class="lbl">{T("Our vision", "رؤيتنا")}</h2><p class="stmt">{T(*VISION)}</p></div>'
          f'<div><h2 class="lbl">{T("Our mission", "رسالتنا")}</h2><p class="stmt">{T(*MISSION)}</p></div></div></div></section>')

    b1 = (logo_tile("mrsam", ar) + '<h3>' + T("Mrsam", "مرسام") + '</h3><p>'
          + T("An AI lab and software company in Saudi Arabia. It designs, builds and runs its own products.",
              "مختبر ذكاء اصطناعي وشركة برمجيات في المملكة العربية السعودية، يصمم منتجاته ويبنيها ويديرها بنفسه.")
          + f'</p><p><a href="{pre}/businesses/#mrsam">{T("About Mrsam", "عن مرسام")}</a></p>')
    b2 = (logo_tile("casho", ar) + '<h3>' + T("Casho", "كاشو") + '</h3><p>'
          + T("An online marketplace for Saudi Arabia with a shop, reels, live shows, auctions and trades.",
              "سوق إلكتروني للمملكة العربية السعودية، فيه متجر وريلز وبثوث مباشرة ومزادات ومبادلة.")
          + f'</p><p><a href="{pre}/businesses/#casho">{T("About Casho", "عن كاشو")}</a></p>')
    biz = sec(T("Our businesses", "أعمالنا"), T("Two products under KZARCO. Each keeps its own name and identity.", "منتجان تحت مظلة KZARCO، ولكل منهما اسمه وهويته."),
              cards([b1, b2], "cards--2"))

    w = [("Software and AI", "Applications, AI and data technologies: the activities in our commercial registration.",
          "البرمجيات والذكاء الاصطناعي", "التطبيقات وتقنيات الذكاء الاصطناعي والبيانات، وهي الأنشطة المقيدة في سجلنا التجاري."),
         ("Our own products", "We design, build and run products under our own names.", "منتجاتنا الخاصة", "نصمم منتجاتنا ونبنيها وندير تشغيلها بأسمائها الخاصة."),
         ("Commerce", "Casho connects buyers and sellers in Saudi Arabia, with payments held until the order arrives.", "التجارة",
          "يجمع كاشو البائعين والمشترين في المملكة، ويُحفظ المبلغ حتى يصل الطلب.")]
    what = sec(T("What we do", "ماذا نعمل"), "", cards([f"{ib(i)}<h3>{T(a, c)}</h3><p>{T(b, d)}</p>" for (a, b, c, d), i in zip(w, ("chip", "tools", "store"))], "cards--3"))

    idx = '<ul class="secidx">' + "".join(
        f'<li class="rv">{ib(SEC_ICON[s[0]])}<div><h3><a href="{pre}/activities/#{s[1]}">{T(s[2], s[3])}</a></h3><p>{T(s[4], s[5])}</p></div></li>' for s in SECTORS) + "</ul>"
    sectors = sec(T("Sectors", "القطاعات"),
                  T("The activities in our commercial registration and those we plan to add, grouped by sector. Planned activities are subject to Ministry of Commerce approval and applicable licences.",
                    "الأنشطة المقيدة في سجلنا التجاري والأنشطة التي نخطط لإضافتها، مرتبة حسب القطاع. وتخضع الأنشطة المخطط لها لموافقة وزارة التجارة وللتراخيص اللازمة."),
                  idx + f'<p class="more"><a href="{pre}/activities/">{T("View all activities", "عرض جميع الأنشطة")}</a></p>')

    values = sec(T("Our values", "قيمنا"), T("What guides our decisions.", "ما يوجّه قراراتنا."),
                 pillars([(T(a, c), T(b, d)) for a, b, c, d in VALUES[:4]], "pillars--4")
                 + f'<p class="more"><a href="{pre}/about/#values">{T("All our values", "جميع قيمنا")}</a></p>')
    how = sec(T("How we work", "كيف نعمل"), T("The principles behind the way we build.", "المبادئ التي نبني عليها."),
              pillars([(T(a, c), T(b, d)) for a, b, c, d in APPROACH], "pillars--4")
              + f'<p class="more"><a href="{pre}/about/#approach">{T("Our approach", "منهجنا")}</a></p>')

    rec = f'''<dl class="record"><div><dt>{T("Registered name", "الاسم المسجل")}</dt><dd>{T(ENNAME, ARNAME)}</dd></div>
<div><dt>{T("CR number", "رقم السجل التجاري")}</dt><dd class="num" dir="ltr">4030528659</dd></div>
<div><dt>{T("Country", "الدولة")}</dt><dd>{T("Saudi Arabia", "المملكة العربية السعودية")}</dd></div></dl>
<p class="more"><a href="{pre}/activities/">{T("View activities", "عرض الأنشطة")}</a></p>'''
    record = sec(T("Company record", "بيانات الشركة"), "", rec)

    cta = (f'<section class="cta">{art("cta")}<div class="wrap"><div class="cta__g"><div><h2>{T("Partner with us", "كن شريكًا لنا")}</h2>'
           f'<p>{T("We welcome conversations with partners, investors and anyone who shares our aim of building useful technology in Saudi Arabia.", "نرحّب بالحوار مع الشركاء والمستثمرين وكل من يشاركنا هدف بناء تقنية نافعة في المملكة العربية السعودية.")}</p></div>'
           f'<p class="btns"><a class="btn btn--primary" href="{pre}/contact/">{T("Start a conversation", "ابدأ المحادثة")}</a></p></div></div></section>')

    if ar:
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "Organization", "@id": BASE + "/#org", "name": "الخزينة الريادية", "alternateName": ["KZARCO"], "legalName": ARNAME, "url": BASE + "/ar/",
             "logo": {"@type": "ImageObject", "url": BASE + "/assets/img/logo-512.png", "width": 512, "height": 512},
             "email": EMAIL, "address": {"@type": "PostalAddress", "addressCountry": "SA"},
             "identifier": {"@type": "PropertyValue", "propertyID": "السجل التجاري", "value": "4030528659"},
             "brand": [{"@type": "Brand", "name": "Mrsam", "url": "https://mrsam.io/ar/"}, {"@type": "Brand", "name": "Casho", "url": "https://appcasho.com/"}]},
            {"@type": "WebSite", "@id": BASE + "/#site", "url": BASE + "/", "name": "KZARCO", "publisher": {"@id": BASE + "/#org"}, "inLanguage": ["en", "ar"]}]}
    else:
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "Organization", "@id": BASE + "/#org", "name": "Al Khazina Al Riyadiyah", "alternateName": ["KZARCO"], "legalName": ENNAME, "url": BASE + "/",
             "logo": {"@type": "ImageObject", "url": BASE + "/assets/img/logo-512.png", "width": 512, "height": 512},
             "email": EMAIL, "address": {"@type": "PostalAddress", "addressCountry": "SA"},
             "identifier": {"@type": "PropertyValue", "propertyID": "Commercial Registration", "value": "4030528659"},
             "brand": [{"@type": "Brand", "name": "Mrsam", "url": "https://mrsam.io/"}, {"@type": "Brand", "name": "Casho", "url": "https://appcasho.com/"}]},
            {"@type": "WebSite", "@id": BASE + "/#site", "url": BASE + "/", "name": "KZARCO", "publisher": {"@id": BASE + "/#org"}, "inLanguage": ["en", "ar"]}]}
    page(L, "home", title, desc, hero + facts + vm + biz + what + sectors + values + how + record + cta, ld)


def build_about(L):
    ar = L == "ar"
    T = lambda e, a: a if ar else e
    pre = "/ar" if ar else ""
    title = T("About: vision, values and governance | KZARCO", "من نحن: الرؤية والقيم والحوكمة | الخزينة الريادية")
    desc = T("About Al Khazina Al Riyadiyah (KZARCO): who we are, the meaning of our name, our vision, mission and values, our approach, and our commitments on governance and compliance.",
             "تعرّف على شركة الخزينة الريادية (KZARCO): من نحن، ومعنى اسمنا، ورؤيتنا ورسالتنا وقيمنا، ومنهجنا، والتزاماتنا في الحوكمة والالتزام النظامي.")
    ph = phead(L, T("About", "من نحن"), T("A Saudi company for technology and its products.", "شركة سعودية للتقنية ومنتجاتها."),
               T("Al Khazina Al Riyadiyah (KZARCO) is the parent company of Mrsam and Casho.", "شركة الخزينة الريادية (KZARCO) هي الشركة الأم لمرسام وكاشو."))

    who = sec(T("Who we are", "من نحن"), "", raw=T(
        "<p>Al Khazina Al Riyadiyah Information Technology Company is a Saudi company registered under commercial registration 4030528659. KZARCO is its short brand name. The company works in software, artificial intelligence and data, plans to grow in import and trade across many sectors subject to approval, and is the parent company of Mrsam and Casho.</p>"
        "<p>We build and back products. We design, build and run our own, and we describe our work plainly: what we do today, what we plan, and what still depends on approval.</p>",
        "<p>شركة الخزينة الريادية لتقنية المعلومات شركة سعودية مسجلة بالسجل التجاري رقم 4030528659، واسمها المختصر KZARCO. تعمل الشركة في البرمجيات والذكاء الاصطناعي والبيانات، وتخطط للتوسع في الاستيراد والتجارة في قطاعات عديدة رهنًا بالموافقة، وهي الشركة الأم لمرسام وكاشو.</p>"
        "<p>نبني المنتجات وندعمها: نصمّم منتجاتنا ونبنيها وندير تشغيلها بأنفسنا، ونتحدث عن عملنا بوضوح: ما نقوم به اليوم، وما نخطط له، وما يتوقف على الموافقة.</p>"), sid="who")

    name = sec(T("The name", "معنى الاسم"), "", raw=T(
        '<p>Al Khazina means “the treasury”: a place where value is kept and grown. Al Riyadiyah means “pioneering”: the spirit of those who start first and take the initiative.</p>'
        '<p>Together the name reads as “the pioneering treasury”: a company that looks after value and builds something new with it.</p>',
        '<p>«الخزينة» هي المكان الذي تُحفظ فيه القيمة وتنمو. و«الريادية» نسبة إلى الريادة، أي السبق وروح المبادرة، كما في «ريادة الأعمال».</p>'
        '<p>والاسم معًا: «الخزينة الريادية»، أي شركة تحفظ القيمة وتبني بها ما هو جديد.</p>'), sid="name")

    mark_txt = T("The mark is a solid K, the foundation, with a blue slash rising from its top: forward movement, technology and a spark of progress.",
                 "الشعار حرف K متين يمثّل الأساس، تعلوه شَرطة زرقاء صاعدة ترمز إلى التقدّم والتقنية وشرارة الانطلاق.")
    mark = (f'<section class="sec" id="mark"><div class="wrap"><div class="in"><div class="sh"><h2>{T("The mark", "الشعار")}</h2><div class="sec__b"><div class="markrow">'
            f'<figure class="clear"><img class="wm wm--l" src="/assets/img/kzarco-wordmark-color.svg" width="240" height="42" alt="KZARCO" loading="lazy"><img class="wm wm--d" src="/assets/img/kzarco-wordmark-white.svg" width="240" height="42" alt="KZARCO" loading="lazy"></figure>'
            f'<p>{mark_txt}</p></div></div></div></div></div></section>')

    vision = sec(T("Vision", "الرؤية"), "", raw=T(
        f'<p class="stmt">{VISION[0]}</p><p>We aim to build a diversified group: technology products on one side, and the import and trade of everyday goods on the other, both held to the same standards of quality, honesty and service. Our long-term ambition is to become a publicly listed company, when the business is ready.</p>',
        f'<p class="stmt">{VISION[1]}</p><p>نطمح إلى بناء مجموعة متنوعة: منتجات تقنية من جهة، واستيراد السلع اليومية والتجارة بها من جهة أخرى، وكلاهما بمعايير واحدة من الجودة والأمانة وخدمة العميل. وطموحنا بعيد المدى أن نصبح شركة مدرجة في السوق المالية حين يكون العمل مهيأً لذلك.</p>'), sid="vision")
    mission = sec(T("Mission", "الرسالة"), "", raw=T(
        f'<p class="stmt">{MISSION[0]}</p><p>We run our own digital products in Arabic and English, and we plan to grow our trading activities across the sectors on our activities page, subject to Ministry of Commerce approval and applicable licences. We hold ourselves to a simple standard: say what we do, and do what we say.</p>',
        f'<p class="stmt">{MISSION[1]}</p><p>ندير منتجاتنا الرقمية بالعربية والإنجليزية، ونخطط لتوسيع نشاطنا التجاري في القطاعات المعروضة في صفحة الأنشطة، رهنًا بموافقة وزارة التجارة والتراخيص اللازمة. ونلزم أنفسنا بمعيار بسيط: أن نقول ما نعمل، وأن نعمل ما نقول.</p>'), sid="mission")

    vrows = "".join(f'<li class="rv"><span class="n">{i:02d}</span><h3>{T(a, c)}</h3><p>{T(b, d)}</p></li>' for i, (a, b, c, d) in enumerate(VALUES, 1))
    values = sec(T("Values", "القيم"), T("Five values guide how we decide and how we treat the people we work with.", "خمس قيم توجّه قراراتنا وطريقة تعاملنا مع من نعمل معهم."),
                 f'<ol class="vlist">{vrows}</ol>', sid="values")

    approach = sec(T("Our approach", "منهجنا"), T("How we build, in four principles.", "كيف نبني، في أربعة مبادئ."),
                   cards([f"<h3>{T(a, c)}</h3><p>{T(b, d)}</p>" for a, b, c, d in APPROACH], "cards--2"), sid="approach")

    gov_rows = [(T("Applicable laws", "الالتزام بالأنظمة"), T("We commit to operate in line with the laws and regulations that apply in Saudi Arabia.", "نلتزم بأن نعمل وفق الأنظمة واللوائح المعمول بها في المملكة العربية السعودية.")),
                (T("Transparency", "الشفافية"), T("We describe our activities plainly, and we present planned activities as planned until they are approved.", "نعرّف بأنشطتنا بوضوح، ونذكر الأنشطة المخطط لها على أنها مخطط لها إلى أن تتم الموافقة عليها.")),
                (T("Accountability", "المساءلة"), T("We take responsibility for our products and decisions, and we accept that we must answer for them.", "نتحمّل مسؤولية منتجاتنا وقراراتنا، ونقبل المساءلة عنها.")),
                (T("Data protection and customer trust", "حماية البيانات وثقة العملاء"), T("We commit to handle personal data with care and to protect the trust that customers place in us.", "نلتزم بالتعامل مع البيانات الشخصية بعناية، وبحماية الثقة التي يمنحنا إياها عملاؤنا.")),
                (T("Responsible use of AI", "الاستخدام المسؤول للذكاء الاصطناعي"), T("We commit to use AI to serve people, to review its results where they matter, and to keep decisions in human hands.", "نلتزم باستخدام الذكاء الاصطناعي لخدمة الناس، ومراجعة نتائجه حيث تكون مؤثرة، وإبقاء القرار بيد الإنسان."))]
    gov = sec(T("Governance and compliance", "الحوكمة والالتزام"),
              T("Our principles for operating responsibly. They are commitments we make to ourselves and to the people we serve.", "مبادئنا للعمل بمسؤولية، وهي التزامات نقطعها على أنفسنا وللمعنيين بخدماتنا."),
              '<dl class="sheet sheet--wide">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in gov_rows) + "</dl>"
              + f'<p class="src">{T("These are commitments and principles. They are not certifications, and they do not replace any licence or approval that a regulator may require.", "هذه التزامات ومبادئ نسير عليها، وليست شهادات اعتماد، ولا تغني عن أي ترخيص أو موافقة تطلبها الجهات المختصة.")}</p>', sid="governance")

    ident = [(T("Registered name", "الاسم المسجل"), T(ENNAME, ARNAME)), (T("Commercial Registration", "السجل التجاري"), '<span dir="ltr" class="num">4030528659</span>'),
             (T("Brand", "العلامة"), "KZARCO"), (T("Country", "الدولة"), T("Saudi Arabia", "المملكة العربية السعودية"))]
    identity = sec(T("Corporate identity", "الهوية المؤسسية"), T("The company’s legal identity, as registered.", "الهوية النظامية للشركة كما هي مسجلة."),
                   '<dl class="sheet">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in ident) + "</dl>"
                   + f'<p class="more"><a href="{pre}/contact/">{T("Contact details and legal identity", "بيانات التواصل والهوية النظامية")}</a></p>', sid="identity")
    page(L, "about", title, desc, ph + who + name + mark + vision + mission + values + approach + gov + identity)


def build_businesses(L):
    ar = L == "ar"
    T = lambda e, a: a if ar else e
    title = T("Our businesses: Mrsam and Casho | KZARCO", "أعمالنا: مرسام وكاشو | الخزينة الريادية")
    desc = T("Mrsam, an AI lab and software company, and Casho, a live-commerce marketplace for Saudi Arabia, are products of KZARCO.",
             "مرسام، مختبر الذكاء الاصطناعي وشركة البرمجيات، وكاشو، سوق التجارة بالبث المباشر في المملكة، منتجان تحت مظلة الخزينة الريادية.")
    ph = phead(L, T("Our businesses", "أعمالنا"), T("Mrsam and Casho.", "مرسام وكاشو."),
               T("Two products under KZARCO. Each keeps its own name, logo and website.", "منتجان تحت مظلة KZARCO، ولكل منهما اسمه وشعاره وموقعه."))
    rel = sec(T("KZARCO and its products", "KZARCO ومنتجاتها"), "", raw=T(
        "<p>KZARCO is the parent company of Mrsam and Casho. Mrsam is the AI lab and software company that builds and runs Casho, and Casho is the marketplace that people use.</p>"
        "<p>Each product keeps its own name, logo and website. KZARCO is the company behind them.</p>",
        "<p>KZARCO هي الشركة الأم لمرسام وكاشو. ومرسام هو مختبر الذكاء الاصطناعي وشركة البرمجيات التي تبني كاشو وتديره، وكاشو هو السوق الذي يستخدمه الناس.</p>"
        "<p>ولكل منتج اسمه وشعاره وموقعه الخاص، وتبقى KZARCO الشركة التي تقف خلفها.</p>"))

    def panel(pid, name, kind, lead, what, who, diff, link_url, link_txt, icons):
        h3 = lambda t: f"<h3>{t}</h3>"
        return (f'<section class="biz" id="{pid}"><div class="wrap"><div class="grid"><div class="biz__n"><h2>{name}</h2>{logo_tile(kind, ar)}</div>'
                f'<div class="biz__b"><p class="lead">{lead}</p>{h3(T("What it is", "ما هو"))}<p>{what}</p>{h3(T("Who it serves", "لمن يعمل"))}<p>{who}</p>'
                f'{h3(T("What makes it different", "ما الذي يميّزه"))}{plain(diff, icons)}'
                f'<p><a class="ext" href="{link_url}" rel="noopener">{link_txt}</a></p></div></div></div></section>')

    p1 = panel("mrsam", T("Mrsam", "مرسام"), "mrsam",
               T("Mrsam is an AI lab and software company in Saudi Arabia. It designs, builds and runs its own products, from the first idea to the app store.",
                 "مرسام مختبر ذكاء اصطناعي وشركة برمجيات في المملكة العربية السعودية، يصمم منتجاته ويبنيها ويديرها بنفسه، من أول فكرة إلى متجر التطبيقات."),
               T("A lab and a software company at once: it applies AI and builds software, and turns both into products that people use. Its first product is Casho.",
                 "مختبر وشركة برمجيات في آن واحد: يطبّق الذكاء الاصطناعي ويبني البرمجيات، ويحوّلهما إلى منتجات يستخدمها الناس. وأول منتجاته كاشو."),
               T("Mrsam works first for its own products and the people who use them, and brings its AI and software work to them.",
                 "يعمل مرسام أولًا من أجل منتجاته والناس الذين يستخدمونها، ويضع عمله في الذكاء الاصطناعي والبرمجيات في خدمتها."),
               [T("It designs, builds and runs each product itself, from the first idea to the app store.", "يصمم كل منتج ويبنيه ويديره بنفسه، من أول فكرة إلى متجر التطبيقات."),
                T("AI is applied inside real products: search, pricing, writing and safety checks.", "يُوظَّف الذكاء الاصطناعي داخل منتجات حقيقية: بحث وتسعير وكتابة وفحص أمان."),
                T("Its first product is Casho, which it builds and runs.", "أول منتجاته كاشو، وهو يبنيه ويديره.")],
               "https://mrsam.io/ar/" if ar else "https://mrsam.io/", T("Visit mrsam.io", "زيارة موقع مرسام"), ("code", "chip", "bag"))
    p2 = panel("casho", T("Casho", "كاشو"), "casho",
               T("Casho is an online marketplace for Saudi Arabia, built and run by Mrsam.", "كاشو سوق إلكتروني للمملكة العربية السعودية، بناه مرسام ويديره."),
               T("One marketplace with a shop, reels, live shows, auctions and trades.", "سوق واحد فيه متجر وريلز وبثوث مباشرة ومزادات ومبادلة."),
               T("Buyers and sellers in Saudi Arabia, in Arabic and English.", "المشترون والبائعون في المملكة العربية السعودية، بالعربية والإنجليزية."),
               [T("Several ways to buy and sell in one place: shop, reels, live shows, auctions and trades.", "طرق متعددة للبيع والشراء في مكان واحد: متجر وريلز وبثوث مباشرة ومزادات ومبادلة."),
                T("AI tools: smart search, price tips, listing text and photo safety checks.", "أدوات ذكاء اصطناعي: بحث ذكي واقتراح أسعار وأوصاف منتجات وفحص سلامة الصور."),
                T("Payments are held until the order arrives, or can be paid in installments with Tamara.", "المبلغ محفوظ حتى يصل الطلب، أو يمكن الدفع بالتقسيط مع تمارا."),
                T("Available in Arabic and English.", "متاح بالعربية والإنجليزية."),
                T("An iPhone app, coming soon to the App Store.", "تطبيق للآيفون، قريبًا على متجر تطبيقات آبل.")],
               "https://appcasho.com/", T("Visit appcasho.com", "زيارة موقع كاشو"), ("store", "chip", "box", "book", "device"))
    page(L, "businesses", title, desc, ph + rel + p1 + p2)


def build_activities(L):
    ar = L == "ar"
    T = lambda e, a: a if ar else e
    title = T("Activities | KZARCO", "الأنشطة | الخزينة الريادية")
    desc = T("Registered and planned commercial activities of Al Khazina Al Riyadiyah Information Technology Company, grouped by sector.",
             "الأنشطة التجارية المقيدة والمخطط لها لشركة الخزينة الريادية لتقنية المعلومات، مرتبة حسب القطاع.")
    ph = phead(L, T("Activities", "الأنشطة"), T("Our activities.", "أنشطتنا."), T("Our commercial activities, listed by sector.", "أنشطتنا التجارية، مرتبة حسب القطاع."))
    nm = lambda s: T(s[2], s[3])
    jump = (f'<nav class="jump" aria-label="{T("Sectors", "القطاعات")}"><div class="wrap"><ul>'
            + "".join(f'<li><a href="#{s[1]}">{ic(SEC_ICON[s[0]])}{E(nm(s))}</a></li>' for s in SECTORS) + '</ul></div></nav>')

    def block(s, tag="h3"):
        items = "".join(f"<li>{E(a[2] if ar else a[3])}</li>" for a in ACTS if a[0] == s[0])
        return f'<{tag} class="grp">{ib(SEC_ICON[s[0]])}<span>{E(nm(s))}</span></{tag}><p class="gdesc">{T(s[4], s[5])}</p><ul class="alist">{items}</ul>'

    tag_r = T('<span class="tag tag--reg">Registered</span>', '<span class="tag tag--reg">مقيد</span>')
    tag_p = T('<span class="tag tag--plan">Planned</span>', '<span class="tag tag--plan">مخطط</span>')
    b1 = (f'<section class="sec" id="registered"><div class="wrap"><div class="in"><div class="sh"><h2>{T("Registered activities", "الأنشطة المقيدة")} {tag_r}</h2>'
          f'<div class="sec__b"><p>{T("These activities are listed in the company’s commercial registration.", "هذه الأنشطة مقيدة في السجل التجاري للشركة.")}</p></div></div>'
          f'<div class="grpsec">{block(SECTORS[0])}</div></div></div></section>')
    notice = T("Planned activities are subject to Ministry of Commerce approval and applicable licences. They are not yet registered, and the final decision rests with the Ministry.",
               "الأنشطة المخطط لها تخضع لموافقة وزارة التجارة وللتراخيص اللازمة. وهي غير مقيدة بعد، والقرار النهائي فيها للوزارة.")
    groups = "".join(f'<section class="grpsec" id="{s[1]}">{block(s)}</section>' for s in SECTORS[1:])
    b2 = (f'<section class="sec"><div class="wrap"><div class="in"><div class="sh"><h2>{T("Planned activities", "الأنشطة المخطط لها")} {tag_p}</h2></div>'
          f'<p class="notice">{notice}</p>{groups}</div></div></section>')
    page(L, "activities", title, desc, ph + jump + b1 + b2)


def build_contact(L):
    ar = L == "ar"
    T = lambda e, a: a if ar else e
    title = T("Contact | KZARCO", "تواصل معنا | الخزينة الريادية")
    desc = T("Contact Al Khazina Al Riyadiyah (KZARCO) by email about partnerships and investment, media and business enquiries.",
             "تواصل مع شركة الخزينة الريادية (KZARCO) عبر البريد الإلكتروني بشأن الشراكات والاستثمار والاستفسارات الإعلامية والتجارية.")
    ph = phead(L, T("Contact", "تواصل معنا"), T("Write to us.", "راسلنا."), T("For partnerships, products or general enquiries.", "للشراكات والمنتجات والاستفسارات العامة."))
    mail = f'<a href="mailto:{EMAIL}" dir="ltr">{EMAIL}</a>'
    email = f'<section class="sec"><div class="wrap"><p class="email">{mail}</p></div></section>'
    blocks = [(T("Partnerships and investment", "الشراكات والاستثمار"),
               T("If you would like to partner with KZARCO or discuss investment, write to us with a short introduction and what you have in mind.",
                 "إن رغبت في الشراكة مع KZARCO أو في مناقشة فرصة استثمارية، فراسلنا بنبذة موجزة عنك وعمّا تفكر فيه.")),
              (T("Media enquiries", "الاستفسارات الإعلامية"),
               T("Journalists and editors can write to us with questions about the company, Mrsam or Casho.",
                 "يمكن للصحفيين والمحررين مراسلتنا بأسئلتهم عن الشركة أو مرسام أو كاشو.")),
              (T("Business enquiries", "الاستفسارات التجارية"),
               T("For questions about our products and activities, or about working together, write to us at the same address.",
                 "للاستفسار عن منتجاتنا وأنشطتنا، أو عن إمكانية العمل معًا، راسلنا على العنوان نفسه."))]
    cs = cards([f"{ib(i)}<h3>{a}</h3><p>{b}</p><p>{mail}</p>" for (a, b), i in zip(blocks, ("link", "printer", "bag"))], "cards--3")
    topics = sec(T("Enquiries", "الاستفسارات"), T("All enquiries go to one address and are sorted by topic.", "تصل جميع الاستفسارات إلى عنوان واحد، ويجري توجيهها بحسب موضوعها."), cs)
    include = sec(T("What to include in your message", "ما الذي تضمّنه رسالتك"), "", raw=plain([
        T("Your name and the organisation you represent, if any.", "اسمك والجهة التي تمثّلها، إن وُجدت."),
        T("The reason you are writing, in a few clear lines.", "سبب مراسلتك في أسطر قليلة واضحة."),
        T("The product or activity your message relates to, if any.", "المنتج أو النشاط الذي تتعلق به رسالتك، إن وُجد."),
        T("Your preferred language: Arabic or English.", "لغتك المفضلة: العربية أو الإنجليزية.")]))
    rows = ([(T("Registered name (Arabic)", "الاسم المسجل"), f'<span lang="ar" data-ar-legal>{ARNAME}</span>')] if not ar else [(T("", "الاسم المسجل"), ARNAME)])
    if not ar:
        rows.append(("Name in English", ENNAME))
    rows += [(T("Brand", "العلامة"), "KZARCO"), (T("Commercial Registration", "السجل التجاري"), '<span dir="ltr" class="num">4030528659</span>'),
             (T("Country", "الدولة"), T("Saudi Arabia", "المملكة العربية السعودية"))]
    dl = '<dl class="sheet">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows) + "</dl>"
    note = f'<p class="src">{T("This website has no forms or analytics. It stores only your light/dark preference in your browser.", "لا يحتوي هذا الموقع على نماذج أو أدوات تحليل، ولا يحفظ في متصفحك سوى تفضيلك للوضع الفاتح أو الداكن.")}</p>'
    legal = f'<section class="sec"><div class="wrap"><div class="in"><div class="sh"><h2>{T("Legal identity", "البيانات النظامية")}</h2><div class="sec__b">{dl}{note}</div></div></div></div></section>'
    page(L, "contact", title, desc, ph + email + topics + include + legal)


def build_404():
    h = head("en", "404", "Page not found | KZARCO", "Page not found.", "/", "/ar/", noindex=True)
    hd = header("en", "404", "/ar/")
    main = '''<main id="main"><section class="sec nf"><div class="wrap">
<div class="nf__b"><h1>Page not found.</h1><p class="lead">The page you asked for does not exist.</p><p class="btns"><a class="btn btn--primary" href="/">Go to the home page</a></p></div>
<div class="nf__b" lang="ar" dir="rtl"><h1>الصفحة غير موجودة.</h1><p class="lead">الصفحة التي طلبتها غير موجودة.</p><p class="btns"><a class="btn" href="/ar/">الذهاب إلى الصفحة الرئيسية</a></p></div>
</div></section></main>'''
    (OUT / "404.html").write_text(h + "\n" + hd + "\n" + main + "\n" + footer("en"), encoding="utf-8")


for L in ("en", "ar"):
    build_home(L); build_about(L); build_businesses(L); build_activities(L); build_contact(L)
build_404()

# ---------- SEO files ----------
(OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: https://kzarco.com/sitemap.xml\n")
urls = []
for k, pe, pa in PAGES:
    for p in (pe, pa):
        urls.append(f'''  <url>
    <loc>{BASE}{p}</loc>
    <lastmod>{BUILD_DATE}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE}{pe}"/>
    <xhtml:link rel="alternate" hreflang="ar" href="{BASE}{pa}"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{pe}"/>
  </url>''')
(OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")
(OUT / "llms.txt").write_text(f'''# KZARCO (Al Khazina Al Riyadiyah / الخزينة الريادية)

> Al Khazina Al Riyadiyah Information Technology Company (شركة الخزينة الريادية لتقنية المعلومات) is a Saudi company in technology and trade, brand name KZARCO, commercial registration 4030528659. Its products are Mrsam (مرسام), an AI lab and software company, and Casho (كاشو), an online marketplace for Saudi Arabia with a shop, reels, live shows, auctions and trades.

Website: https://kzarco.com (English) and https://kzarco.com/ar/ (Arabic). Contact: {EMAIL}.

## Pages
- [About](https://kzarco.com/about/): who we are, the meaning of the name, vision, mission, values, approach, and governance and compliance commitments
- [Our businesses](https://kzarco.com/businesses/): Mrsam and Casho, what they are, who they serve and what makes them different
- [Activities](https://kzarco.com/activities/): registered and planned activities by sector; planned activities are subject to Ministry of Commerce approval
- [Contact](https://kzarco.com/contact/): partnerships and investment, media and business enquiries

## Products
- [Mrsam (مرسام)](https://mrsam.io/): AI lab and software company in Saudi Arabia
- [Casho (كاشو)](https://appcasho.com/): marketplace for Saudi Arabia, Arabic and English; iPhone app coming soon to the App Store
''', encoding="utf-8")
print("built")
