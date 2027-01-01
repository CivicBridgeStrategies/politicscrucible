import re
#!/usr/bin/env python3
"""PoliticsCrucible site builder. Plain Python 3, no installs needed.

Reads  content/stories.json and content/config.json
Writes index.html, congress.html, white-house.html, policy.html, newsletter.html,
       membership.html, about.html, 404.html, rss.xml, sitemap.xml, robots.txt,
       and one page per story in s/<slug>/index.html

Run it by hand with:  python3 build.py
On GitHub it runs automatically every time you save a change (see .github/workflows/deploy.yml).
"""
import json, urllib.parse, os, re, shutil, html, hashlib
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "content/config.json"), encoding="utf-8"))
STORIES = json.load(open(os.path.join(ROOT, "content/stories.json"), encoding="utf-8")).get("stories", [])

SECTIONS = [("Congress", "congress", ""), ("White House", "white-house", "wh"), ("Policy", "policy", "pol"), ("Campaigns", "campaigns", "camp")]
HOME_SECTIONS = SECTIONS[:3]
# Topic pages: (label, slug, tag, parent hero slug, blurb)
POLICY_TOPICS = [
  ("Defense", "defense", "Defense", "policy", "The Pentagon, the military, war powers and national security."),
  ("Energy", "energy", "Energy", "policy", "Oil, gasoline, power and the rules that set what you pay."),
  ("Economy", "economy", "Economy", "policy", "Economic policy, prices, jobs, taxes and trade, and how they reach your wallet."),
  ("Healthcare", "healthcare", "Healthcare", "policy", "Medicaid, Medicare, insurance, drug prices and public health."),
  ("Appropriations", "appropriations", "Appropriations", "policy", "Spending bills, shutdown deadlines and the fight over the federal budget."),
  ("Tech", "tech", "Tech", "policy", "Artificial intelligence, chips, privacy and the rules for technology."),
  ("Crucible", "crucible", "Crucible", "policy", "Everything else from Washington: immigration, courts, agriculture and more."),
]
WASH_TOPICS = [
  ("House", "house", "House", "congress", "The House of Representatives: votes, leadership and the fights on the floor."),
  ("Senate", "senate", "Senate", "congress", "The Senate: votes, nominations and the rules that shape what passes."),
]
NAV = [
  ("Policy", "policy", [(n, s) for n, s, *_ in POLICY_TOPICS]),
  ("Washington", "washington", [("House", "house"), ("Senate", "senate"), ("White House", "white-house"), ("Campaigns", "campaigns")]),
]
SEC_SLUG = {n: s for n, s, _ in SECTIONS}
SEC_CLASS = {n: c for n, _, c in SECTIONS}
CSS_V = hashlib.md5(open(os.path.join(ROOT, "assets/site.css"), "rb").read()).hexdigest()[:8]  # cache-buster
SITE_URL = (CFG.get("siteUrl") or "").rstrip("/")
NAME = CFG.get("siteName", "PoliticsCrucible")

def esc(t): return html.escape(str(t if t is not None else ""), quote=True)

def slugify(t):
    t = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return t[:70].strip("-") or "story"

def parse_date(s):
    try: return datetime.strptime(s, "%Y-%m-%d")
    except Exception: return datetime(2000, 1, 1)

def minutes(t):
    m = re.search(r"(\d{1,2}):(\d{2})\s*(AM|PM)", t or "", re.I)
    if not m: return 0
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    return h * 60 + int(m.group(2))

# prepare stories: slug, sort newest first
for i, s in enumerate(STORIES):
    s["_i"] = i
    s["_d"] = parse_date(s.get("date", ""))
    base = s.get("slug") or (s["_d"].strftime("%Y-%m-%d") + "-" + slugify(s.get("headline", "")))
    s["_slug"] = base
STORIES.sort(key=lambda s: (s["_d"], minutes(s.get("time")), s["_i"]), reverse=True)
seen = {}
for s in STORIES:  # make slugs unique
    k = s["_slug"]; seen[k] = seen.get(k, 0) + 1
    if seen[k] > 1: s["_slug"] = f"{k}-{seen[k]}"

def when(s, short=True):
    d = s["_d"]
    ds = d.strftime("%b ") + str(d.day) if short else d.strftime("%B ") + str(d.day) + d.strftime(", %Y")
    return f"{ds} · {s['time']}" if s.get("time") else ds

def url(s, base): return f"{base}s/{s['_slug']}/"

def md(text):
    """Tiny, safe markdown: paragraphs, ## headings, - lists, > quotes, **bold**, *italic*, [links](https://...)."""
    def inline(t):
        t = esc(t)
        t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", t)
        return t
    out = []
    for blk in re.split(r"\n\s*\n", (text or "").strip()):
        lines = [l for l in blk.split("\n") if l.strip()]
        if not lines: continue
        if lines[0].startswith("## "): out.append(f"<h2>{inline(lines[0][3:])}</h2>"); lines = lines[1:]
        if not lines: continue
        if all(l.lstrip().startswith(("- ", "* ")) for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l.lstrip()[2:])}</li>" for l in lines) + "</ul>")
        elif lines[0].startswith("> "):
            out.append("<blockquote>" + inline(" ".join(l.lstrip("> ") for l in lines)) + "</blockquote>")
        else:
            out.append("<p>" + inline(" ".join(lines)) + "</p>")
    return "\n".join(out)

LOGO = ('<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="48" fill="#0b1530"/>'
        '<circle cx="50" cy="50" r="43" fill="none" stroke="#c8102e" stroke-width="2.5"/>'
        '<path d="M50 12c3 9 12 14 12 26 0 6-3 10-7 13 1-5-1-8-5-11-1 5-5 7-5 12 0 3 1 5 3 6-6-2-10-7-10-14 0-11 8-18 12-32z" fill="#e8702a"/>'
        '<text x="50" y="77" text-anchor="middle" font-family="Georgia,serif" font-weight="700" font-size="25" fill="#fff" letter-spacing="1">PC</text></svg>')
SKYLINE = ('<svg viewBox="0 0 800 200" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><g fill="none" stroke="#fff" stroke-width="2">'
           '<path d="M80 200V120h40v80M120 200v-90h50v90M170 200V100h60v100M230 200v-70h40v70M300 200V80h30M330 200V60h30v140M360 200V40h14v160M374 200V60h30v140M404 200V80h30M434 200V100h60v100M494 200V120h50v80M544 200V130h40v70M584 200V110h50v90"/></g></svg>')

def sign_form(fid, base):
    bid = (CFG.get("newsletterBeehiivFormId") or "").strip()
    if re.fullmatch(r"[0-9a-f-]{36}", bid):
        trim = " trim" if CFG.get("newsletterTrimBeehiiv", True) else ""
        return (f'<div class="embedbox{trim}"><script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" '
                f'data-beehiiv-form="{bid}"></script></div>')
    emb = (CFG.get("newsletterEmbedUrl") or "").strip()
    if emb.startswith("https://embeds.beehiiv.com/") or emb.startswith("https://subscribe-forms.beehiiv.com/"):
        return (f'<div class="embedbox"><iframe src="{esc(emb)}" title="Subscribe to the newsletter" loading="lazy" '
                f'frameborder="0" scrolling="no" style="width:100%;height:150px;border:0;background:transparent"></iframe></div>')
    act = CFG.get("newsletterFormAction") or ""
    field = esc(CFG.get("newsletterEmailField") or "email")
    attrs = f'action="{esc(act)}" method="post"' if act else 'data-soon="1"'
    return (f'<form class="sign" {attrs}><label for="{fid}" class="sr">Email address</label>'
            f'<input id="{fid}" type="email" name="{field}" required placeholder="Your email address" autocomplete="email">'
            f'<button class="btn light" type="submit">Subscribe free</button></form><div class="msg" role="status"></div>')

def head(base, title, desc, path, og_type="website", extra="", noindex=False):
    canon = f"{SITE_URL}/{path}" if SITE_URL else ""
    og_img = f"{SITE_URL}/assets/og.png" if SITE_URL else f"{base}assets/og.png"
    robots = '<meta name="robots" content="noindex">' if CFG.get("showSampleNotice") or noindex else ""
    handle = CFG.get("handle", "")
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>try{{var t=localStorage.getItem("pc-theme");if(!t&&window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)t="dark";if(t)document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>
<title>{esc(title)}</title>
<meta name="claude:search" content="PoliticsCrucible is a political news site and newsletter covering Congress, the White House and policy. It has a homepage with a lead story, latest headlines, section pages, story pages, a newsletter signup, a membership page and an about page. Navy, red and ember-orange editorial design, similar in layout to Washington insider news sites.">
<meta name="description" content="{esc(desc)}">
{robots}
{f'<link rel="canonical" href="{esc(canon)}">' if canon else ''}
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
{f'<meta property="og:url" content="{esc(canon)}">' if canon else ''}
<meta property="og:image" content="{esc(og_img)}">
<meta name="twitter:card" content="summary_large_image">
{f'<meta name="twitter:site" content="@{esc(handle)}">' if handle else ''}
<link rel="icon" href="{base}assets/seal-180.png" type="image/png">
<link rel="apple-touch-icon" href="{base}assets/seal-180.png">
<link rel="alternate" type="application/rss+xml" title="{esc(NAME)}" href="{base}rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;0,8..60,700;1,8..60,400&family=Inter:wght@400;500;600;700;800&family=Libre+Franklin:wght@400;500;600;700&family=Playfair+Display:wght@700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{base}assets/site.css?v={CSS_V}">
{extra}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
'''

def top(base, active=""):
    notice = ('<div class="notice"><b>Sample content.</b> The stories on this site are placeholders. '
              'Replace them in the editor (or <code>content/stories.json</code>), then switch this banner off in Site settings.</div>'
              if CFG.get("showSampleNotice") else "")
    def nl(label, href, key):
        return f'<a class="nl{" on" if active == key else ""}" href="{href}">{label}</a>'
    nav = ""
    for label, slug, kids in NAV:
        on = active == slug or active in [k for _, k in kids]
        links = "".join(f'<a href="{base}{k}.html">{kn}</a>' for kn, k in kids)
        nav += (f'<div class="dd"><a class="nl{" on" if on else ""}" href="{base}{slug}.html">{label}</a>'
                f'<button class="chev" type="button" aria-label="Show {label} topics" aria-expanded="false"><svg viewBox="0 0 12 8" width="12" height="8" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 1.5l5 5 5-5"/></svg></button>'
                f'<div class="sub">{links}</div></div>')
    nav += nl("Newsletter", f"{base}newsletter.html", "newsletter") + nl("Membership", f"{base}membership.html", "membership") + nl("About", f"{base}about.html", "about")
    return f'''{notice}
<div class="util"><div class="wrap"><span class="date" id="today"></span><span class="links"><button class="theme" type="button" aria-label="Switch between light and dark display"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg><span>Dark mode</span></button><a href="{base}membership.html">Become a member</a><a href="{esc(CFG.get('xUrl', '#'))}">Follow on X</a></span></div></div>
<header class="mast"><div class="wrap">
  <a class="brand" href="{base}index.html" aria-label="{esc(NAME)} home"><img src="{base}assets/seal.png" width="46" height="46" alt="" class="seal"><span><span class="word">Politics<i>Crucible</i></span><span class="tag">The melting point of politics</span></span></a>
  <a class="btn" href="{base}newsletter.html">Get the newsletter</a>
  <button class="burger" aria-label="Menu" aria-expanded="false">&#9776;</button>
</div></header>
<nav class="main" aria-label="Primary"><div class="wrap">{nav}<span class="sp"></span></div></nav>
<main id="main">
'''

def foot(base):
    mail = CFG.get("contactEmail", "")
    return f'''</main>
<footer><div class="wrap">
  <div class="fc">
    <div><div class="fb">Politics<i>Crucible</i></div><p>The melting point of politics. What Washington passed, what it blocked, and what it costs you.</p></div>
    <div><h4>Coverage</h4>{''.join(f'<a href="{base}{s}.html">{n}</a>' for n, s, _ in [("Policy","policy",0),("Washington","washington",0)] + SECTIONS[:2] + SECTIONS[3:])}</div>
    <div><h4>{esc(NAME)}</h4><a href="{base}newsletter.html">Newsletter</a><a href="{base}membership.html">Membership</a><a href="{base}about.html">About and standards</a><a href="{base}archive.html">Archive</a><a href="{base}photo-credits.html">Photo credits</a><a href="{base}wire.html">Official Wire</a><a href="{base}rss.xml">RSS</a></div>
    <div><h4>Connect</h4><a href="{esc(CFG.get('xUrl', '#'))}">X: @{esc(CFG.get('handle', ''))}</a>{f'<a href="mailto:{esc(mail)}">{esc(mail)}</a>' if mail else ''}</div>
  </div>
  <div class="legal">&copy; {datetime.now().year} {esc(NAME)}. All rights reserved. {esc(NAME)} is independent.</div>
</div></footer>
<script src="{base}assets/site.js?v={CSS_V}"></script>
</body>
</html>
'''

def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    open(full, "w", encoding="utf-8").write(content)

def kick(s):
    c = SEC_CLASS.get(s.get("section"), "")
    a = ' <span class="badge">Analysis</span>' if s.get("analysis") else ""
    return f'<span class="kick {c}">{esc(s.get("section"))}</span>{a}'


# ---------------- wire (official headlines you chose to show) and sponsor
def load_json(path, default):
    try: return json.load(open(os.path.join(ROOT, path), encoding="utf-8"))
    except Exception: return default

WIRE = sorted([i for i in load_json("content/wire_official.json", {}).get("items", []) if i.get("show") and i.get("link", "").startswith("http")],
              key=lambda i: i.get("published", ""), reverse=True)

def wire_when(i):
    try:
        from zoneinfo import ZoneInfo
        from datetime import timezone
        d = datetime.strptime(i["published"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(ZoneInfo("America/New_York"))
    except Exception:
        d = parse_date((i.get("published") or "")[:10])
    return d.strftime("%b ") + str(d.day)

def wire_li(i):
    text = (i.get("plain") or "").strip() or i.get("title", "")
    return (f'<li><span class="src">{esc(i.get("source"))}</span><span class="wt">{esc(text)}</span>'
            f'<span class="meta">{esc(wire_when(i))} · <a href="{esc(i["link"])}" rel="noopener">Read the official source</a></span></li>')

def wire_section(i):
    s = i.get("source", "")
    if s.startswith("Congress.gov"): return "Congress"
    if s.startswith(("White House", "Federal Register")): return "White House"
    return ""

def wire_box(base, limit=8, items=None):
    items = WIRE if items is None else items
    if not items: return ""
    more = f'<a class="more-link" href="{base}wire.html">See all official wire items</a>' if len(items) > limit or items is not WIRE else ""
    return (f'<section class="wire" aria-labelledby="wh"><div class="wire-h"><h2 id="wh">Official Wire</h2>'
            f'<span class="meta">Selected by our editors from government sources</span></div>'
            f'<ul>{"".join(wire_li(i) for i in items[:limit])}</ul>{more}</section>')

def sponsor_html(base, compact=False):
    sp = CFG.get("sponsor") or {}
    url_ = (sp.get("url") or "").strip()
    if not (sp.get("enabled") and url_.startswith("http")): return ""
    img = (sp.get("image") or "").strip()
    if img and not img.startswith("http"): img = base + img.lstrip("/")
    im = f'<img src="{esc(img)}" alt="{esc(sp.get("name"))}" loading="lazy">' if img else ""
    return (f'<aside class="sponsor{" compact" if compact else ""}" aria-label="Sponsored"><span class="sp-label">Sponsored</span>'
            f'<a href="{esc(url_)}" rel="sponsored noopener" target="_blank">{im}<span class="sp-text"><b>{esc(sp.get("name"))}</b>'
            f'<span>{esc(sp.get("headline"))}</span></span></a></aside>')

def wire_page():
    base = ""
    h = head(base, f"Official Wire | {NAME}", "Headlines from official government sources, selected by our editors.", "wire.html") + top(base, "wire")
    h += '<section class="page-h"><div class="wrap"><span class="kick">Official Wire</span><h1>From the official record</h1><p>Items from Congress, the White House and federal records, picked by our editors. Each links to the original government source.</p></div></section>\n<div class="wrap"><div class="list wirepage">'
    h += (f'<ul class="wire-list">{"".join(wire_li(i) for i in WIRE[:60])}</ul>' if WIRE else "<p>Nothing selected yet.</p>")
    h += "</div></div>\n" + foot(base)
    write("wire.html", h)

# ---------------- homepage

# ---------------- original illustrated artwork (one scene per section) and optional photos
_W='fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
def _cols(x0,x1,y0,y1,n):
    st=(x1-x0)/(n-1)
    return "".join(f'<path d="M{x0+i*st:.1f} {y0}V{y1}"/>' for i in range(n))
SCENES = {
 "Congress": ('<svg viewBox="0 0 800 450" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><g '+_W+'>'
   '<path d="M60 410H740M90 396H710M120 382H680"/><path d="M150 382V300H650V382M150 300L400 262 650 300"/>'+_cols(180,620,300,382,12)+
   '<path d="M330 262V210H470V262M330 210H470"/>'+_cols(340,460,210,262,7)+
   '<path d="M322 210C322 120 478 120 478 210"/><path d="M400 118V210M360 128C346 150 340 180 340 210M440 128C454 150 460 180 460 210M380 120C372 150 370 180 370 210M420 120C428 150 430 180 430 210"/>'
   '<path d="M388 118H412V100H388ZM392 100C392 86 408 86 408 100M400 86V62"/><path d="M60 300H150V382M650 300H740V382"/></g></svg>'),
 "White House": ('<svg viewBox="0 0 800 450" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><g '+_W+'>'
   '<path d="M50 410H750M80 396H720"/><path d="M110 396V290H690V396M110 290H690M110 270H690V290"/>'
   '<path d="M300 290V230L400 190 500 230V290M300 230H500M330 218L400 190 470 218"/>'+_cols(315,485,230,290,6)+
   '<path d="M315 290H485V396H315Z"/>'
   +"".join(f'<rect x="{x}" y="{y}" width="26" height="38" rx="2"/>' for x in (140,190,240,540,590,640) for y in (305,350))+
   '<path d="M110 270V250H690V270M130 250V238M170 250V238M210 250V238M250 250V238M550 250V238M590 250V238M630 250V238M670 250V238"/>'
   '<path d="M720 396V150"/><path d="M720 156H780L760 176 780 196H720"/></g></svg>'),
 "Policy": ('<svg viewBox="0 0 800 450" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><g '+_W+'>'
   '<path d="M60 410H740"/><path d="M190 380V90H420L470 140V380Z"/><path d="M420 90V140H470"/>'
   '<path d="M225 150H385M225 185H440M225 220H440M225 255H400M225 290H440"/>'
   '<circle cx="330" cy="345" r="26"/><path d="M318 345L327 355 344 335"/>'
   '<path d="M520 380V300M580 380V240M640 380V170M700 380V110"/><path d="M505 380H715"/>'
   '<path d="M515 280L580 220 640 150 705 90M705 90H675M705 90V120"/></g></svg>'),
}
def art_html(s, size="lead"):
    img = (s.get("image") or "").strip()
    sec = s.get("section") or "Congress"
    hsh = sum(ord(c) for c in s.get("headline", ""))
    gx, gy = 30 + (hsh * 7) % 50, 40 + (hsh * 13) % 40
    cls = {"Congress": "sec-c", "White House": "sec-w", "Policy": "sec-p", "Campaigns": "sec-c"}.get(sec, "sec-c")
    if img:
        if img.startswith("http"): src = img
        elif img.startswith("commons:"):
            src = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(img[8:].replace(" ", "_")) + ("?width=640" if size == "thumb" else "?width=1280")
        else: src = BASE_FOR_IMG + img.lstrip("/")
        full = s.get("imageCredit") or ""
        short = full.replace("Photo: ", "").split(" / ")[0] if size == "thumb" else full
        cr = ""
        return (f'<div class="art scene has-photo {cls} {size}" style="--gx:{gx}%;--gy:{gy}%">{SCENES.get(sec, SCENES["Congress"])}'
                f'<img src="{esc(src)}" alt="{esc(s.get("imageAlt",""))}" loading="lazy" referrerpolicy="no-referrer" onerror="this.parentNode.classList.add(\'nophoto\');this.remove()">{cr}</div>')
    return f'<div class="art scene {cls} {size}" style="--gx:{gx}%;--gy:{gy}%" role="img" aria-label="Illustration">{SCENES.get(sec, SCENES["Congress"])}</div>'
BASE_FOR_IMG = ""

def credit_cap(s):
    c = (s.get("imageCredit") or "").strip()
    if not (s.get("image") and c): return ""
    c = re.sub(r"^(Photo|Image):\s*", "", c)
    return f'<p class="cap"><span class="cap-l">Credit</span>{esc(c)}</p>'

def homepage():
    base = ""
    lead = next((s for s in STORIES if s.get("lead")), STORIES[0] if STORIES else None)
    rest = [s for s in STORIES if s is not lead]
    brk = next((s for s in STORIES if s.get("breaking")), None)
    h = head(base, f"{NAME} | The melting point of politics", "Congress, the White House and policy: what Washington passed, what it blocked, and what it costs you.", "")
    h += top(base)
    if brk:
        h += f'<div class="brk"><div class="wrap"><b>Breaking</b><a href="{url(brk, base)}">{esc(brk["headline"])}</a></div></div>\n'
    h += '<div class="wrap"><section class="hero" aria-label="Top stories">\n'
    if lead:
        h += (f'<div class="lead"><a href="{url(lead, base)}" tabindex="-1" aria-hidden="true">{art_html(lead)}</a>{kick(lead)}'
              f'<h1><a href="{url(lead, base)}">{esc(lead["headline"])}</a></h1><p>{esc(lead.get("dek"))}</p>'
              f'<div class="meta">{esc(lead.get("byline"))} · {esc(when(lead))}</div></div>')
    h += '<aside class="latest"><h2>Latest</h2><ul>' + "".join(
        f'<li><div class="tx">{kick(s)}<a href="{url(s, base)}">{esc(s["headline"])}</a><div class="meta">{esc(when(s))}</div></div><a class="th" href="{url(s, base)}" tabindex="-1" aria-hidden="true">{art_html(s,"thumb")}</a></li>' for s in rest[:6]
    ) + '</ul></aside></section></div>\n'
    sp = sponsor_html(base)
    if sp: h += f'<div class="wrap">{sp}</div>\n'
    h += f'''<section class="band" id="subscribe"><div class="wrap">
  <div><span class="kick">Free daily newsletter</span><h2>Start your day knowing what Washington did overnight.</h2><p>Crucible Morning: the votes, orders and rulings that matter, in five minutes, every weekday.</p></div>
  <div>{sign_form("em1", base)}<div class="fine">Free. No spam. Unsubscribe any time.</div></div>
</div></section>
<div class="wrap"><div class="cols">
'''
    for n, slug, _ in HOME_SECTIONS:
        items = [s for s in rest if s.get("section") == n][:3]
        h += f'<section id="{slug}"><h2 class="blk-h"><a href="{base}{slug}.html">{n}</a></h2><div>' + "".join(
            f'<article>{(chr(60)+"a href=" + chr(34) + url(s, base) + chr(34) + " tabindex=" + chr(34) + "-1" + chr(34) + " aria-hidden=" + chr(34) + "true" + chr(34) + chr(62) + art_html(s, "card") + chr(60) + "/a" + chr(62)) if i == 0 else ""}<a href="{url(s, base)}">{esc(s["headline"])}</a><p>{esc(s.get("dek"))}</p><div class="meta">{esc(when(s))}</div></article>' for i, s in enumerate(items)
        ) + '</div></section>\n'
    h += '</div>' + wire_box(base) + '''
  <section class="ledger" aria-labelledby="lh"><span class="kick">The Crucible Ledger</span><h2 id="lh">What they passed. What they blocked. What it costs you.</h2>
    <p>Our signature tracker turns every major bill, order and vote into three plain answers, so you never have to read the fine print to know what happened.</p>
    <div class="three">
      <div class="cell p"><h3>Passed</h3><p>What became law or took effect, with the vote count and who voted which way.</p></div>
      <div class="cell b"><h3>Blocked</h3><p>What stalled, who stopped it, and what could revive it.</p></div>
      <div class="cell c"><h3>Costs you</h3><p>The dollar impact on a household, a business or a state budget, with the math shown.</p></div>
    </div>
  </section>
  <div class="two">
'''
    pop = [s for s in STORIES if s.get("popular")][:3]
    if pop:
        h += '<section class="pop"><h2 class="blk-h">Popular</h2><ol>' + "".join(
            f'<li><div><a href="{url(s, base)}">{esc(s["headline"])}</a><p>{esc(s.get("dek"))}</p></div></li>' for s in pop) + '</ol></section>'
    h += f'''<section class="promo"><span class="kick">Crucible Pro</span><h2>For people who need to know first.</h2><p>Membership for readers who work in and around Washington.</p>
      <ul><li>Three daily briefings</li><li>Breaking alerts before they hit social</li><li>The full Crucible Ledger archive</li><li>Member-only briefings and events</li></ul>
      <a class="btn light" href="{base}membership.html">See membership</a></section>
  </div>
</div>
'''
    h += foot(base)
    write("index.html", h)

# ---------------- section pages
HERO = {
  "congress": ("United States Capitol - west front.jpg", "Photo: Architect of the Capitol / Wikimedia Commons"),
  "white-house": ("White House.jpg", "Photo: Ed Brown / Wikimedia Commons"),
  "policy": ("Government-Vedder-Highsmith.jpeg", "Photo: Carol M. Highsmith / Library of Congress"),
  "campaigns": ("HICKORY TOWN HALL AND POLLING PLACE - NARA - 552509.jpg", "Photo: National Archives"),
}
def hero_url(slug):
    f = HERO[slug][0]
    return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(f.replace(" ", "_")) + "?width=1600"

def _listing(base, h, items):
    h += '<div class="list">'
    if not items: h += "<p>No stories yet.</p>"
    for s in items:
        h += (f'<article class="row"><div class="tx">{kick(s)}<a class="hl" href="{url(s, base)}">{esc(s["headline"])}</a>'
              f'<p>{esc(s.get("dek"))}</p><div class="meta">{esc(s.get("byline"))} · {esc(when(s))}</div></div>'
              f'<a class="th" href="{url(s, base)}" tabindex="-1" aria-hidden="true">{art_html(s,"thumb")}</a></article>')
    return h + '</div>'

def _page(slug, title, blurb, items, hero, active, wire_items=None):
    base = ""
    h = head(base, f"{title} | {NAME}", f"Latest {title} coverage from {NAME}.", f"{slug}.html")
    h += top(base, active)
    h += f'<section class="page-h hero" style="--hero:url(\'{hero_url(hero)}\')"><div class="wrap"><span class="kick">Coverage</span><h1>{title}</h1><p>{esc(blurb)}</p></div></section>\n<div class="wrap">{wire_box(base, 5, wire_items or [])}'
    h = _listing(base, h, items) + '</div>\n' + foot(base)
    write(f"{slug}.html", h)

def has_tag(s, t): return t in (s.get("tags") or [])

def section_pages():
    for n, slug, cls in SECTIONS:
        items = [s for s in STORIES if s.get("section") == n or (n == "Campaigns" and has_tag(s, "Campaigns"))]
        blurb = {"Campaigns": "Elections, the 2028 race and the polls, runoffs and fights shaping who holds power.",
                 "Congress": "The House and the Senate: what passed, what stalled and what comes next.",
                 "White House": "The president's orders, announcements and decisions, and what they mean for you.",
                 "Policy": "The rules, programs and spending decisions that reach your life."}.get(n, f"The latest from {n}, newest first.")
        _page(slug, n, blurb, items, slug, slug if slug in ("policy", "white-house", "campaigns", "congress") else slug,
              [w for w in WIRE if wire_section(w) == n])
    # Washington: everything from Congress, the White House and the campaigns
    items = [s for s in STORIES if s.get("section") in ("Congress", "White House", "Campaigns")]
    _page("washington", "Washington", "Congress, the White House and the campaigns, in one stream, newest first.", items, "congress", "washington")
    for n, slug, tag, hero, blurb in POLICY_TOPICS + WASH_TOPICS:
        _page(slug, n, blurb, [s for s in STORIES if has_tag(s, tag)], hero, slug)

# ---------------- story pages
def story_pages():
    global BASE_FOR_IMG
    shutil.rmtree(os.path.join(ROOT, "s"), ignore_errors=True)
    base = "../../"
    BASE_FOR_IMG = base
    for s in STORIES:
        title = f"{s['headline']} | {NAME}"
        path = f"s/{s['_slug']}/"
        iso = s["_d"].strftime("%Y-%m-%d")
        ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": s["headline"], "description": s.get("dek", ""),
              "datePublished": iso, "author": {"@type": "Organization", "name": s.get("byline") or NAME},
              "publisher": {"@type": "Organization", "name": NAME}}
        extra = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
        h = head(base, title, s.get("dek") or s["headline"], path, "article", extra)
        h += top(base, SEC_SLUG.get(s.get("section"), ""))
        srcs = [x for x in (s.get("sources") or []) if x.get("url")]
        src_html = ""
        if srcs:
            src_html = '<div class="srcs"><h3>Sources</h3><ul>' + "".join(
                f'<li><a href="{esc(x["url"])}" rel="noopener">{esc(x.get("label") or x["url"])}</a></li>' for x in srcs) + '</ul></div>'
        note = '<p class="analysis-note">This piece is analysis. It reflects the judgment of the author, not just the facts of the event.</p>' if s.get("analysis") else ""
        link = f"{SITE_URL}/{path}" if SITE_URL else ""
        share = ""
        if link:
            from urllib.parse import quote
            share = f'<a class="btn ghost" href="https://x.com/intent/post?text={quote(s["headline"])}&url={quote(link)}" rel="noopener">Share on X</a>'
        more = [x for x in STORIES if x.get("section") == s.get("section") and x is not s][:3]
        more_html = ""
        if more:
            more_html = '<div class="more"><h2 class="blk-h">More from ' + esc(s.get("section")) + '</h2>' + "".join(
                f'<article><a href="{url(x, base)}">{esc(x["headline"])}</a><div class="meta">{esc(when(x))}</div></article>' for x in more) + '</div>'
        h += f'''<div class="wrap"><article class="story">
  <div class="crumbs"><a href="{base}{SEC_SLUG.get(s.get("section"), "index")}.html">{esc(s.get("section"))}</a></div>
  <div>{kick(s)}</div>
  <h1>{esc(s["headline"])}</h1>
  <p class="dek">{esc(s.get("dek"))}</p>
  <div class="story-art">{art_html(s, "hero")}</div>{credit_cap(s)}
  <div class="by"><b>By {esc(s.get("byline"))}</b> · <time datetime="{iso}">{esc(when(s, short=False))}</time></div>
  {note}
  <div class="art-body">{md(s.get("body"))}</div>
  {src_html}
  <div class="share">{share}<a class="btn ghost" href="{base}newsletter.html">Get Crucible Morning</a></div>
</article>
<aside class="story-side">
  {sponsor_html(base, True)}
  <div class="mini-sign"><span class="kick">Free newsletter</span><h3>Crucible Morning</h3><p>The day in Washington, in five minutes.</p>{sign_form("em3", base)}</div>
  {more_html}
</aside></div>
'''
        h += foot(base)
        write(path + "index.html", h)
    BASE_FOR_IMG = ""

# ---------------- static pages
def static_pages():
    base = ""
    # newsletter
    h = head(base, f"Newsletter | {NAME}", "Crucible Morning: the daily briefing on Congress, the White House and policy.", "newsletter.html") + top(base, "newsletter")
    h += f'''<section class="page-h"><div class="wrap"><span class="kick">Newsletter</span><h1>Crucible Morning</h1><p>Your five-minute briefing on Congress, the White House and policy. Free, every weekday.</p></div></section>
<section class="band" style="margin:0"><div class="wrap"><div><h2>Join the free list</h2><p>Be first to read it when we launch.</p></div><div>{sign_form("em2", base)}<div class="fine">Free. Unsubscribe any time.</div></div></div></section>
<div class="wrap"><div class="issue">
  <div class="cardx"><h3>What is in every issue</h3><ol><li><b>The Big Story:</b> the one thing that moved overnight.</li><li><b>Congress:</b> votes, deadlines and the whip count.</li><li><b>White House:</b> orders, schedule and signals.</li><li><b>Policy:</b> the fine print and the cost.</li><li><b>The Ledger:</b> passed, blocked, what it costs you.</li></ol></div>
  <div class="cardx"><h3>Our promise</h3><p>Fast, short and checked. Facts come first, and anything that is our analysis is labeled as analysis. We name our sources and correct our errors in public.</p></div>
</div></div>
''' + foot(base)
    write("newsletter.html", h)
    # membership
    h = head(base, f"Membership | {NAME}", "Free and Crucible Pro membership options.", "membership.html") + top(base, "membership")
    h += f'''<section class="page-h"><div class="wrap"><span class="kick">Membership</span><h1>Know first. Understand fully.</h1><p>Start free. Upgrade when you need the full picture.</p></div></section>
<div class="wrap"><div class="tiers">
  <div class="tier"><h2>Free</h2><div class="price">$0</div><ul><li>Crucible Morning newsletter</li><li>Top stories on the site</li><li>Daily posts on X</li></ul><a class="btn ghost" href="newsletter.html">Subscribe free</a></div>
  <div class="tier feat"><h2>Crucible Pro</h2><div class="price">Pricing announced at launch</div><ul><li>Everything in Free</li><li>Three daily briefings</li><li>Breaking alerts</li><li>Full Crucible Ledger archive</li><li>Member briefings and events</li></ul><a class="btn" href="newsletter.html">Join the waitlist</a></div>
  <div class="tier"><h2>Teams</h2><div class="price">Custom pricing</div><ul><li>Everything in Pro</li><li>Seats for your whole office</li><li>Custom briefings</li></ul><a class="btn ghost" href="about.html">Contact us</a></div>
</div></div>
''' + foot(base)
    write("membership.html", h)
    # about
    mail = esc(CFG.get("contactEmail", ""))
    h = head(base, f"About and standards | {NAME}", "Our mission and standards.", "about.html") + top(base, "about")
    xurl = esc(CFG.get('xUrl', '#'))
    def pic(slug): return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(HERO[slug][0].replace(" ", "_")) + "?width=700"
    h += f'''<section class="ab-hero"><div class="wrap"><div><span class="kick">About us</span><h1>Politics, put through the fire.</h1><p>{esc(NAME)} is an independent political news site and newsletter, built to deliver high meaningful and measurable latest news from Washington DC. We report what Washington passed, what it blocked, and what it costs you.</p></div><img src="assets/seal.png" alt="{esc(NAME)} seal" width="300" height="300"></div></section>
<section class="ab-stats"><div class="wrap"><div><b>3</b><span>Beats we cover</span></div><div><b>5 min</b><span>Daily briefing</span></div><div><b>Free</b><span>Newsletter</span></div><div><b>Linked</b><span>Sources on every story</span></div></div></section>
<div class="wrap">
<section class="ab-sec"><span class="kick">Our mission</span><h2>Keep what is real</h2><p class="lede">A crucible is where materials are heated until only what is real remains. That is the job. We take the noise of Congress, the White House and policy and keep what matters, so you can see how decisions made in Washington reach your life.</p></section>
<section class="ab-sec"><span class="kick">What we cover</span><h2>Three beats, one briefing</h2>
<div class="ab-cards">
<a class="ab-card" href="congress.html"><div class="pic" style="background-image:url('{pic("congress")}')"></div><div class="in"><h3>Congress</h3><p>Votes, deadlines and the fight over what passes.</p></div></a>
<a class="ab-card" href="white-house.html"><div class="pic" style="background-image:url('{pic("white-house")}')"></div><div class="in"><h3>White House</h3><p>Orders, schedules and the signals behind them.</p></div></a>
<a class="ab-card" href="policy.html"><div class="pic" style="background-image:url('{pic("policy")}')"></div><div class="in"><h3>Policy</h3><p>The fine print, who it affects and what it costs.</p></div></a>
</div></section>
<section class="ab-sec"><span class="kick">How we work</span><h2>Our standards</h2>
<div class="ab-steps">
<div class="ab-step"><i>1</i><h3>Facts first</h3><p>News is reported as news, in plain words.</p></div>
<div class="ab-step"><i>2</i><h3>Analysis is labeled</h3><p>Opinion and analysis never pass as reporting.</p></div>
<div class="ab-step"><i>3</i><h3>Show the sources</h3><p>We link to the bills, votes, orders and filings.</p></div>
<div class="ab-step"><i>4</i><h3>Correct in public</h3><p>If we get it wrong, we fix it and say so.</p></div>
</div></section>
</div>
<section class="ab-cta"><div class="wrap"><div><h2>Start your morning with the facts</h2><p>Tips and corrections? Message us on X.</p></div><div class="acts"><a class="btn" href="newsletter.html">Get the newsletter</a><a class="btn light" href="{xurl}">Follow on X</a></div></div></section>
''' + foot(base)
    write("about.html", h)
    # 404
    base = "/"
    h = head(base, f"Page not found | {NAME}", "Page not found.", "404.html", noindex=True) + top(base)
    h += '<section class="page-h"><div class="wrap"><span class="kick">404</span><h1>That page has melted away.</h1><p>Try the homepage, or pick a section from the menu.</p></div></section>\n' + foot(base)
    write("404.html", h)
    # 404 uses root-relative base only when served at root; fine on a custom domain.

def archive_page():
    base = ""
    h = head(base, f"Archive | {NAME}", "Every story we have published, newest first.", "archive.html") + top(base, "archive")
    h += '<section class="page-h"><div class="wrap"><span class="kick">Archive</span><h1>Every story</h1><p>All our reporting, newest first. Nothing is removed.</p></div></section>\n<div class="wrap"><div class="list archive">'
    cur = None
    for s in STORIES:
        m = s["_d"].strftime("%B %Y")
        if m != cur:
            h += f'<h2 class="blk-h" style="margin-top:26px">{m}</h2>'; cur = m
        h += (f'<article class="row ar"><div class="tx">{kick(s)}<a class="hl" href="{url(s, base)}">{esc(s["headline"])}</a>'
              f'<div class="meta">{esc(when(s))}</div></div></article>')
    h += '</div></div>\n' + foot(base)
    write("archive.html", h)

def credits_page():
    base = ""
    h = head(base, f"Photo credits | {NAME}", "Credits for the photographs used on this site.", "photo-credits.html") + top(base, "")
    h += '<section class="page-h"><div class="wrap"><span class="kick">Photo credits</span><h1>Photo credits</h1><p>Where our photographs come from. Most are public domain images from the Library of Congress, the National Archives, NASA and other U.S. government collections, and from Wikimedia Commons.</p></div></section>\n<div class="wrap"><div class="list archive">'
    h += '<h2 class="blk-h" style="margin-top:26px">Section and page headers</h2>'
    for slug, (f, cr) in HERO.items():
        h += f'<article class="row ar"><div class="tx"><span class="hl" style="font-size:17px">{esc(slug.replace("-", " ").title())} page</span><div class="meta">{esc(cr)}</div></div></article>'
    h += '<h2 class="blk-h" style="margin-top:26px">Story photographs</h2>'
    for s in STORIES:
        if s.get("image") and s.get("imageCredit"):
            h += (f'<article class="row ar"><div class="tx"><a class="hl" style="font-size:17px" href="{url(s, base)}">{esc(s["headline"])}</a>'
                  f'<div class="meta">{esc(s["imageCredit"])}</div></div></article>')
    h += '</div></div>\n' + foot(base)
    write("photo-credits.html", h)

def feeds():
    items = ""
    for s in STORIES[:30]:
        link = f"{SITE_URL}/s/{s['_slug']}/" if SITE_URL else f"s/{s['_slug']}/"
        pub = s["_d"].strftime("%a, %d %b %Y 12:00:00 +0000")
        items += (f"<item><title>{esc(s['headline'])}</title><link>{esc(link)}</link><guid>{esc(link)}</guid>"
                  f"<pubDate>{pub}</pubDate><description>{esc(s.get('dek'))}</description></item>\n")
    write("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{esc(NAME)}</title>'
          f'<link>{esc(SITE_URL or "/")}</link><description>{esc(CFG.get("tagline", ""))}</description>\n{items}</channel></rss>\n')
    urls = [""] + [f"{s}.html" for _, s, _ in SECTIONS] + [f"{s}.html" for _, s, *_ in POLICY_TOPICS + WASH_TOPICS] + ["washington.html"] + ["newsletter.html", "membership.html", "about.html", "wire.html", "archive.html", "photo-credits.html"] + [f"s/{s['_slug']}/" for s in STORIES]
    sm = "".join(f"<url><loc>{esc(SITE_URL)}/{u}</loc></url>\n" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    if CFG.get("showSampleNotice"):
        write("robots.txt", "User-agent: *\nDisallow: /\n")
    else:
        write("robots.txt", "User-agent: *\nAllow: /\n" + (f"Sitemap: {SITE_URL}/sitemap.xml\n" if SITE_URL else ""))

if __name__ == "__main__":
    homepage(); section_pages(); story_pages(); static_pages(); wire_page(); archive_page(); credits_page(); feeds()
    print(f"Built {len(STORIES)} stories.")
