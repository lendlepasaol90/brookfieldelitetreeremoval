#!/usr/bin/env python3
"""Static site generator. Run:  python3 _build/build.py
Reads _build/site.json + _build/content/*.txt and writes the site to the repo root."""
import json, os, re, html, datetime
from pathlib import Path
from PIL import Image

B = Path(__file__).resolve().parent
ROOT = B.parent
S = json.loads((B / "site.json").read_text())
IMG = S["images"]                      # key -> alt text
DOMAIN = S["domain"].rstrip("/")
CITY, NAME = S["city"], S["name"]
SERVICES = S["services"]               # list of {slug,name,short,img,blurb}
SIZES = {}
for k in IMG:
    with Image.open(ROOT / "assets/img" / f"{k}.webp") as im:
        SIZES[k] = im.size
e = html.escape
WORDS = {}


def inline(t):
    t = e(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)


def img(key, cls="", eager=False, sizes="(min-width:900px) 50vw, 100vw"):
    w, h = SIZES[key]
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img class="{cls}" src="/assets/img/{key}.webp" srcset="/assets/img/{key}-800.webp 800w, '
            f'/assets/img/{key}.webp {w}w" sizes="{sizes}" width="{w}" height="{h}" alt="{e(IMG[key])}" {load}>')


def phone_link(cls="btn btn-ghost", label="Call Now"):
    if S.get("phone"):
        return f'<a class="{cls}" href="tel:{S["phone_tel"]}">{label}: {S["phone"]}</a>'
    return f'<a class="{cls}" href="/contact/" data-phone-placeholder>{label}</a>'


def form(fid, title="Request a Free Estimate", note=""):
    opts = "".join(f"<option>{s['name']}</option>" for s in SERVICES) + "<option>Not sure yet</option>"
    def f(name, label, typ="text", req=True, ac="", extra=""):
        r = ' required aria-required="true"' if req else ""
        return (f'<div class="field"><label for="{fid}-{name}">{label}{"" if req else " <span class=opt>(optional)</span>"}</label>'
                f'<input id="{fid}-{name}" name="{name}" type="{typ}" autocomplete="{ac}"{r}{extra}>'
                f'<p class="err" id="{fid}-{name}-err" role="alert"></p></div>')
    return f'''<form class="qform" id="{fid}" name="estimate-request" method="POST" action="#" enctype="multipart/form-data" novalidate data-lead-form>
<h2 class="qform-title">{title}</h2>{f'<p class="qform-note">{note}</p>' if note else ''}
<div class="frow">{f("name","Full Name",ac="name")}{f("phone","Phone Number","tel",ac="tel")}</div>
{f("email","Email Address","email",ac="email")}
{f("address","Project Address",ac="street-address")}
<div class="frow">{f("city","City",ac="address-level2")}{f("zip","ZIP Code",ac="postal-code",extra=' inputmode="numeric" maxlength="10"')}</div>
<div class="frow"><div class="field"><label for="{fid}-service">Type of Tree Service</label><select id="{fid}-service" name="service" required><option value="">Select a service</option>{opts}</select><p class="err" id="{fid}-service-err" role="alert"></p></div>
<div class="field"><label for="{fid}-ptype">Property Type</label><select id="{fid}-ptype" name="property_type" required><option value="">Select one</option><option>Residential</option><option>Commercial</option></select><p class="err" id="{fid}-ptype-err" role="alert"></p></div></div>
<div class="field"><label for="{fid}-details">Project Description</label><textarea id="{fid}-details" name="details" rows="3" required></textarea><p class="err" id="{fid}-details-err" role="alert"></p></div>
<div class="field"><label for="{fid}-photo">Photo of the tree <span class="opt">(optional)</span></label><input id="{fid}-photo" name="photo" type="file" accept="image/*"><p class="err" id="{fid}-photo-err" role="alert"></p></div>
<div class="hp" aria-hidden="true"><label>Company website<input type="text" name="company_website" tabindex="-1" autocomplete="off"></label></div>
<button class="btn btn-primary btn-block" type="submit"><span class="btn-label">Send My Request</span><span class="spinner" aria-hidden="true"></span></button>
<p class="form-status" role="status" aria-live="polite"></p>
<div class="form-success" hidden tabindex="-1"><h3>Request received</h3><p>Thank you. We have your details and will follow up about your {CITY} area tree project.</p></div>
</form>'''


def service_cards():
    out = ['<div class="svc-grid">']
    for i, s in enumerate(SERVICES, 1):
        out.append(f'<article class="svc-card reveal"><a href="/{s["slug"]}/" class="svc-link"><div class="svc-media">{img(s["img"], sizes="(min-width:900px) 33vw, 100vw")}</div>'
                   f'<div class="svc-body"><span class="svc-num">0{i}</span><h3>{s["name"]}</h3><p>{s["blurb"]}</p><span class="svc-more">Learn more <i aria-hidden="true">&rarr;</i></span></div></a></article>')
    return "".join(out) + "</div>"


def render_body(text, page):
    """Turn the light markup into sections."""
    secs, cur = [], None
    for raw in text.strip().split("\n"):
        line = raw.rstrip()
        if line.startswith("## "):
            head, _, var = line[3:].partition(" | ")
            cur = {"h": head.strip(), "var": var.strip() or "plain", "lines": [], "imgs": []}
            secs.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    out = []
    for n, sec in enumerate(secs):
        body, faqs, steps, extra, band = [], [], [], [], None
        para, lst = [], []
        def flush():
            nonlocal para, lst
            if para:
                body.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
            if lst:
                body.append("<ul class='ticks'>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>"); lst = []
        for line in sec["lines"]:
            if not line.strip():
                flush(); continue
            if line.startswith("@img "):
                sec["imgs"].append(line[5:].strip())
            elif line.startswith("@band "):
                band = line[6:].strip()
            elif line.startswith("@services"):
                flush(); extra.append(service_cards())
            elif line.startswith("@gallery"):
                flush(); extra.append(gallery(line[8:].split()))
            elif line.startswith("@form"):
                flush(); extra.append('<div class="inline-form reveal">' + form(f"f{n}-{page['slug'] or 'home'}") + "</div>")
            elif line.startswith("@areas"):
                flush(); extra.append('<ul class="area-chips">' + "".join(f"<li>{a}</li>" for a in S["areas"]) + "</ul>")
            elif line.startswith("@stats"):
                flush(); extra.append('<div class="stats">' + "".join(
                    f'<div class="stat"><b data-count="{v}">{v}</b><span>{l}</span></div>' for v, l in S["stats"]) + "</div>")
            elif line.startswith("@cta"):
                flush(); body.append(f'<p class="sec-cta"><button class="btn btn-primary" type="button" data-open-quote>Request a Free Estimate</button> {phone_link()}</p>')
            elif re.match(r"\d+\. ", line):
                flush(); t, _, d = line.split(". ", 1)[1].partition(" :: "); steps.append((t, d))
            elif line.startswith("?? "):
                flush(); faqs.append([line[3:], []])
            elif line.startswith("### "):
                flush(); body.append(f"<h3>{inline(line[4:])}</h3>")
            elif line.startswith("- "):
                if para: flush()
                lst.append(line[2:])
            else:
                if lst: flush()
                if faqs and not sec["imgs"] and sec["var"] == "faq":
                    faqs[-1][1].append(line)
                else:
                    para.append(line)
        flush()
        WORDS[page["slug"]] = WORDS.get(page["slug"], 0) + len(" ".join([l for l in sec["lines"] if not l.startswith("@")] + [sec["h"]]).split())
        if steps:
            body.append('<ol class="steps">' + "".join(f'<li class="reveal"><h3>{inline(t)}</h3><p>{inline(d)}</p></li>' for t, d in steps) + "</ol>")
        if faqs:
            page.setdefault("faqs", []).extend((q, " ".join(a)) for q, a in faqs)
            body.append('<div class="faq">' + "".join(
                f'<details class="reveal"><summary><h3>{inline(q)}</h3></summary><div class="faq-a"><p>{inline(" ".join(a))}</p></div></details>' for q, a in faqs) + "</div>")
        hid = re.sub(r"[^a-z0-9]+", "-", sec["h"].lower()).strip("-")
        head = f'<h2 id="{hid}">{inline(sec["h"])}</h2>'
        inner = "".join(body)
        if band:
            out.append(f'<section class="band" aria-labelledby="{hid}"><div class="band-media" data-parallax>{img(band, sizes="100vw")}</div>'
                       f'<div class="band-inner wrap reveal">{head}{inner}</div></section>')
            continue
        if sec["imgs"]:
            figs = "".join(f'<figure class="reveal-img">{img(k)}</figure>' for k in sec["imgs"])
            side = "flip" if n % 2 else ""
            html_ = f'<div class="split {side} {"duo" if len(sec["imgs"]) > 1 else ""}"><div class="split-text reveal">{head}{inner}</div><div class="split-media">{figs}</div></div>'
        else:
            html_ = f'<div class="prose reveal">{head}{inner}</div>'
        out.append(f'<section class="sec sec-{sec["var"]}" aria-labelledby="{hid}"><div class="wrap">{html_}{"".join(extra)}</div></section>')
    return "\n".join(out)


def gallery(keys):
    keys = keys or list(IMG)
    return '<div class="gallery">' + "".join(
        f'<figure class="g-item reveal"><a href="/assets/img/{k}.webp" data-lightbox aria-label="Enlarge photo: {e(IMG[k])}">{img(k, sizes="(min-width:900px) 33vw, 50vw")}</a><figcaption>{e(IMG[k])}</figcaption></figure>'
        for k in keys) + "</div>"


NAV = [("Home", "/"), ("Services", None), ("Our Process", "/our-process/"), ("About Us", "/about/"),
       ("Service Areas", "/service-areas/"), ("Gallery", "/gallery/"), ("Blog", "/blog/"), ("Contact", "/contact/")]


def header(cur):
    items = []
    for label, url in NAV:
        if url is None:
            sub = "".join(f'<li><a href="/{s["slug"]}/">{s["short"]}</a></li>' for s in SERVICES)
            items.append(f'<li class="has-sub"><button type="button" class="nav-btn" aria-expanded="false" aria-controls="svc-menu">Services<i aria-hidden="true"></i></button><ul class="sub" id="svc-menu">{sub}</ul></li>')
        else:
            a = ' aria-current="page"' if url == cur else ""
            items.append(f'<li><a href="{url}"{a}>{label}</a></li>')
    ph = (f'<a class="hd-phone" href="tel:{S["phone_tel"]}">{S["phone"]}</a>' if S.get("phone")
          else '<a class="hd-phone" href="/contact/" data-phone-placeholder>Phone Number Coming Soon</a>')
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="hd" data-header>
<div class="hd-top"><div class="wrap hd-top-in"><span>{S["topline"]}</span>{ph}</div></div>
<div class="wrap hd-in">
<a class="logo" href="/" aria-label="{NAME} home"><span class="logo-mark" data-logo-placeholder aria-hidden="true"></span><span class="logo-text">{S["logo_a"]}<small>{S["logo_b"]}</small></span></a>
<nav class="nav" id="nav" aria-label="Main"><ul>{"".join(items)}</ul></nav>
<div class="hd-cta"><button class="btn btn-primary" type="button" data-open-quote aria-haspopup="dialog" aria-controls="quote-panel">Request a Free Estimate</button>
<button class="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="nav"><span></span><span></span><span></span></button></div>
</div>
</header>
<div class="qp qp-{S["panel"]}" id="quote-panel" role="dialog" aria-modal="true" aria-label="Request a free estimate" hidden>
<div class="qp-back" data-close-quote></div>
<div class="qp-box"><button class="qp-close" type="button" data-close-quote aria-label="Close estimate form">&times;</button>
{form("hq", note=S["form_note"])}</div></div>'''


def footer():
    svc = "".join(f'<li><a href="/{s["slug"]}/">{s["name"]}</a></li>' for s in SERVICES)
    co = "".join(f'<li><a href="{u}">{l}</a></li>' for l, u in NAV if u and u != "/")
    q = f"{CITY}, Wisconsin, USA".replace(" ", "+")
    return f'''<footer class="ft">
<div class="wrap ft-grid">
<div class="ft-brand"><a class="logo" href="/"><span class="logo-mark" data-logo-placeholder aria-hidden="true"></span><span class="logo-text">{S["logo_a"]}<small>{S["logo_b"]}</small></span></a>
<p>{S["footer_blurb"]}</p><p class="ft-phone">{phone_link("ft-link", "Call")}</p>
<button class="btn btn-primary" type="button" data-open-quote>Request a Free Estimate</button></div>
<nav aria-label="Services"><h2>Services</h2><ul>{svc}</ul></nav>
<nav aria-label="Company"><h2>Company</h2><ul>{co}<li><a href="/free-estimate/">Free Estimate</a></li></ul></nav>
<div class="ft-map"><h2>Serving {CITY}, WI</h2><div class="map"><iframe title="Map of {CITY}, Wisconsin" src="https://www.google.com/maps?q={q}&z=12&output=embed" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe></div></div>
</div>
<div class="wrap ft-base"><p>&copy; <span data-year>{datetime.date.today().year}</span> {NAME}. All rights reserved.</p>
<ul><li><a href="/privacy-policy/">Privacy Policy</a></li><li><a href="/terms/">Terms and Conditions</a></li></ul></div>
</footer>
<div class="lightbox" hidden><button type="button" aria-label="Close photo">&times;</button><img alt=""></div>
<script src="/assets/js/main.js" defer></script>'''


def schema(page):
    url = DOMAIN + ("/" + page["slug"] + "/" if page["slug"] else "/")
    biz = {"@type": "LocalBusiness", "@id": DOMAIN + "/#business", "name": NAME, "url": DOMAIN + "/",
           "image": f"{DOMAIN}/assets/img/{S['hero']}.webp",
           "address": {"@type": "PostalAddress", "addressLocality": CITY, "addressRegion": "WI", "addressCountry": "US"},
           "areaServed": [{"@type": "City", "name": a + ", WI"} for a in S["areas"]],
           "knowsAbout": [s["name"] for s in SERVICES]}
    if S.get("phone"): biz["telephone"] = S["phone_tel"]
    g = [biz, {"@type": "Organization", "@id": DOMAIN + "/#org", "name": NAME, "url": DOMAIN + "/"},
         {"@type": "WebSite", "@id": DOMAIN + "/#site", "url": DOMAIN + "/", "name": NAME, "publisher": {"@id": DOMAIN + "/#org"}}]
    crumbs = [("Home", DOMAIN + "/")] + ([(page["crumb"], url)] if page["slug"] else [])
    g.append({"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)]})
    if page.get("service"):
        g.append({"@type": "Service", "name": f"{page['service']} in {CITY}, WI", "serviceType": page["service"],
                  "provider": {"@id": DOMAIN + "/#business"}, "areaServed": {"@type": "City", "name": f"{CITY}, WI"}, "url": url,
                  "description": page["desc"]})
    if page.get("faqs"):
        g.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", a).replace("**", "")}}
            for q, a in page["faqs"]]})
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": g}) + "</script>"


def hero(page):
    k, h1, lead = page.get("hero", S["hero"]), inline(page["h1"]), inline(page.get("lead", ""))
    kick = f'<p class="kicker">{page.get("kicker", "")}</p>' if page.get("kicker") else ""
    if page["slug"] == "":
        return f'''<section class="hero hero-home hero-{S["hero_style"]}">
<div class="hero-media" data-parallax>{img(k, eager=True, sizes="100vw")}</div>
<div class="wrap hero-grid"><div class="hero-copy">{kick}<h1>{h1}</h1><p class="hero-lead">{lead}</p>
<div class="hero-actions"><button class="btn btn-primary btn-lg" type="button" data-open-quote>Request a Free Estimate</button>{phone_link("btn btn-ghost btn-lg")}</div>
<ul class="hero-points">{"".join(f"<li>{p}</li>" for p in S["hero_points"])}</ul></div>
<div class="hero-form">{form("hf", title=S["hero_form_title"])}</div></div></section>'''
    crumb = f'<nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li aria-current="page">{page["crumb"]}</li></ol></nav>'
    return f'''<section class="hero hero-page hero-{S["hero_style"]}"><div class="hero-media" data-parallax>{img(k, eager=True, sizes="100vw")}</div>
<div class="wrap hero-page-in">{crumb}{kick}<h1>{h1}</h1><p class="hero-lead">{lead}</p>
<div class="hero-actions"><button class="btn btn-primary" type="button" data-open-quote>Request a Free Estimate</button>{phone_link()}</div></div></section>'''


def related(page):
    others = [s for s in SERVICES if s["slug"] != page["slug"]]
    cards = "".join(f'<a class="rel reveal" href="/{s["slug"]}/"><h3>{s["name"]}</h3><p>{s["blurb"]}</p></a>' for s in others)
    return f'<section class="sec sec-related"><div class="wrap"><h2>Related tree services in {CITY}</h2><div class="rel-grid">{cards}</div></div></section>'


def final_cta(page):
    fid = "bf-" + (page["slug"] or "home")
    return f'''<section class="sec sec-final" id="estimate"><div class="wrap final-grid"><div class="final-copy reveal"><h2>{S["final_h"]}</h2><p>{S["final_p"]}</p>
<ul class="ticks"><li>Written estimates at no charge</li><li>Clear scope before any work begins</li><li>Residential and commercial properties</li></ul>{phone_link()}</div>
<div class="final-form reveal">{form(fid)}</div></div></section>'''


def page_html(page, body):
    url = DOMAIN + ("/" + page["slug"] + "/" if page["slug"] else "/")
    og = f"{DOMAIN}/assets/img/{page.get('hero', S['hero'])}.webp"
    robots = "noindex, follow" if page.get("noindex") else "index, follow, max-image-preview:large"
    extra = (related(page) if page.get("service") else "") + ("" if page.get("noform") else final_cta(page))
    return f'''<!DOCTYPE html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(page["title"])}</title>
<meta name="description" content="{e(page["desc"])}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{e(page["title"])}">
<meta property="og:description" content="{e(page["desc"])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="{S["theme_color"]}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{S["fonts"]}" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/styles.css">
{schema(page)}
</head>
<body class="site-{S["key"]} page-{page["slug"] or "home"}">
{header("/" + page["slug"] + "/" if page["slug"] else "/")}
<main id="main">
{hero(page)}
{body}
{extra}
</main>
{footer()}
</body>
</html>
'''


def main():
    pages = []
    for f in sorted((B / "content").glob("*.txt")):
        head, _, body = f.read_text().partition("\n---\n")
        page = dict(l.split(": ", 1) for l in head.strip().split("\n"))
        page["slug"] = "" if f.stem == "home" else f.stem.replace("__", "/")
        page.setdefault("crumb", page["h1"])
        pages.append((page, body))
    for page, body in pages:
        b = render_body(body, page)
        out = ROOT / page["slug"] / "index.html" if page["slug"] != "404" else ROOT / "404.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_html(page, b))
    today = datetime.date.today().isoformat()
    urls = [DOMAIN + ("/" + p["slug"] + "/" if p["slug"] else "/") for p, _ in pages if not p.get("noindex")]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    for slug, n in WORDS.items():
        print(f"{n:6d} words  /{slug}")


if __name__ == "__main__":
    main()
