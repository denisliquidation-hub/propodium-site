#!/usr/bin/env python3
"""Builds the Pro Podium Events & Hospitality site in two forms:
   out/site/      -> multi-page static site (for the ZIP / hosting)
   out/preview.html -> one-file, hash-routed preview (for the Artifact)"""
import os, re, shutil, base64, json, sys

BASE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(BASE, "..", "in")
OUT = os.path.join(BASE, "..", "out")
SITE = os.path.join(OUT, "site")

DOMAIN = "https://www.propodiumevents.com"
NAME = "Pro Podium Events & Hospitality"
NAME_HTML = "Pro Podium Events &amp; Hospitality"
TAGLINE = "The support behind every great event."

# Brand logos (Dec 2026): vector versions of the logo files Denis sent.
BRAND = os.path.join(BASE, "brand")
def brand(f): return open(os.path.join(BRAND, f)).read()
logo_light = brand("logo-horizontal.svg")          # horizontal, light ground
logo_dark = brand("logo-horizontal-dark.svg")      # horizontal, dark ground (header)
logo_stacked = brand("logo-stacked.svg")           # stacked, light ground
logo_stacked_dark = brand("logo-stacked-dark.svg") # stacked, dark ground (footer)
icon_svg = open(os.path.join(IN, "icone.svg")).read()
def inline_svg(svg):
    svg = re.sub(r'<title>.*?</title>', '', svg)
    return svg.replace('role="img" aria-label="Pro Podium Events &amp; Hospitality"', 'aria-hidden="true" focusable="false"')
logo_inline = inline_svg(logo_dark)
logo_footer_inline = inline_svg(logo_stacked_dark)
GLOBE_ALT = "Pro Podium Events &amp; Hospitality logo beside a globe with routes linking cities"

STAR = '<span class="star" aria-hidden="true"></span>'
# "Made by" credit in the footer bottom bar: Selena Digital Systems symbol
SDS_SYMBOL = os.path.join(BASE, "sds-symbol.png")

# Google Analytics 4 (property "Pro Podium Events"). Loads only on the public
# domain, so visits to the Railway test link don't count in the reports.
GA_ID = "G-ZX0SN13VWN"
GA_TAG = f'''<script>
if (/(^|\\.)propodiumevents\\.com$/.test(location.hostname)) {{
  var ga = document.createElement("script"); ga.async = true;
  ga.src = "https://www.googletagmanager.com/gtag/js?id={GA_ID}";
  document.head.appendChild(ga);
  window.dataLayer = window.dataLayer || [];
  window.gtag = function(){{window.dataLayer.push(arguments);}};
  gtag("js", new Date());
  gtag("config", "{GA_ID}");
}}
</script>'''

# Microsoft Clarity (heatmaps + session recordings). Set CLARITY_ID to the
# project ID from clarity.microsoft.com; empty = no tag. Public domain only.
CLARITY_ID = "zlzfpxlccv"
CLARITY_TAG = (f'''<script>
if (/(^|\\.)propodiumevents\\.com$/.test(location.hostname)) {{
  (function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
  t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
  y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);}})(window,document,"clarity","script","{CLARITY_ID}");
}}
</script>''' if CLARITY_ID else "")

# IndexNow (Bing, Yandex, Seznam...): the key file /<key>.txt must stay on the site.
INDEXNOW_KEY = "d7443314fabd172aeec2f399cc7619cc"

def ph(v):
    return f'<span class="placeholder">{v}</span>'

sys.path.insert(0, BASE)
from content import *
EMAIL, PHONE = SITE_EMAIL, SITE_PHONE

def tel():
    return f'<a href="tel:{SITE_PHONE_TEL}">{SITE_PHONE}</a>'

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def mail(addr):
    return f'<a href="mailto:{addr}">{addr}</a>'

# ---------- photos ----------
# Free-license stock photos (Unsplash License), self-hosted as WebP in two widths.
# photos.json maps a key (event anchor, service id or category id) to its alt text.
PHOTO_DIR = os.path.join(BASE, "photos")
PHOTOS = json.load(open(os.path.join(BASE, "photos.json"))) if os.path.exists(os.path.join(BASE, "photos.json")) else {}
IMG = {"pre": "", "inline": False}  # set per page by the builders

def photo_src(key, w):
    f = f"{key}-{w}.webp"
    if IMG["inline"]:
        return "data:image/webp;base64," + base64.b64encode(open(os.path.join(PHOTO_DIR, f), "rb").read()).decode()
    return f'{IMG["pre"]}assets/img/photos/{f}'

BRAND_FILES = {"globe-banner-900.webp": "globe-banner-900.webp", "globe-banner-1600.webp": "globe-banner-1600.webp",
               "propodium-logo-stacked.svg": "logo-stacked.svg"}
def brand_src(name):
    if IMG["inline"]:
        mime = "image/svg+xml" if name.endswith(".svg") else "image/webp"
        return f"data:{mime};base64," + base64.b64encode(open(os.path.join(BRAND, BRAND_FILES[name]), "rb").read()).decode()
    return f'{IMG["pre"]}assets/img/{name}'

def lic_url(lic):
    m = re.match(r"CC (BY(?:-SA)?) ([0-9.]+)", lic or "")
    if m:
        return f"https://creativecommons.org/licenses/{m.group(1).lower()}/{m.group(2)}/"
    if (lic or "").startswith("CC0"):
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    return ""

def credit(p):
    if not p.get("author"):
        return ""
    who = f'<a href="{a(p["source"])}" target="_blank" rel="noopener">{esc(p["author"])}</a>'
    lic = p.get("license", "")
    lu = lic_url(lic)
    lic_html = f'<a href="{lu}" target="_blank" rel="noopener">{esc(lic)}</a>' if lu else esc(lic)
    return f'<figcaption class="credit">Photo: {who} / Wikimedia Commons, {lic_html}</figcaption>'

# category cards / home rows reuse one event photo of that category
CARD_PHOTO = {"ev-motorsport": "f1-austin", "ev-sports": "super-bowl", "ev-festivals": "cannes",
              "ev-business": "ces", "ev-government": "un-general-assembly"}

def photo(key, cls="photo", sizes="(max-width: 900px) 100vw, 760px", small=False):
    key = CARD_PHOTO.get(key, key) if key not in PHOTOS else key
    if key not in PHOTOS:
        return ""
    p = PHOTOS[key]
    alt = esc(p["alt"])
    if IMG["inline"] or small:
        img = f'<img src="{photo_src(key, 640)}" width="640" height="360" alt="{alt}" loading="lazy" decoding="async">'
    else:
        img = (f'<img src="{photo_src(key, 1200)}" srcset="{photo_src(key, 640)} 640w, {photo_src(key, 1200)} 1200w" '
               f'sizes="{sizes}" width="1200" height="675" alt="{alt}" loading="lazy" decoding="async">')
    return f'<figure class="{cls}">{img}{credit(p)}</figure>'


# Featured partner band (Dec 2026): Mega Tickets USA, asked by Denis. Never call it a sponsor on this site.
PARTNER_DIR = os.path.join(BASE, "partners")
MTU_URL = "https://www.megaticketsusa.com"
MTU_ALT = ("Mega Tickets USA: Your seat at the biggest shows. Concerts, festivals and sports. "
           "Tickets, hotels and rides at megaticketsusa.com")
def partner_src(w):
    f = f"mega-tickets-usa-{w}.webp"
    if IMG["inline"]:
        return "data:image/webp;base64," + base64.b64encode(open(os.path.join(PARTNER_DIR, f), "rb").read()).decode()
    return f'{IMG["pre"]}assets/img/partners/{f}'

def featured_partner():
    link = f'href="{MTU_URL}" target="_blank" rel="sponsored noopener"'
    img = (f'<img src="{partner_src(1200)}" srcset="{partner_src(640)} 640w, {partner_src(1200)} 1200w" '
           f'sizes="(max-width: 900px) 100vw, 620px" width="1200" height="630" alt="{esc(MTU_ALT)}" loading="lazy" decoding="async">')
    return f'''<section class="section featured-partner" id="ticketing-partner" aria-labelledby="fp-title">
  <div class="wrap">
    <div class="fp-card">
      <a class="fp-media" {link}>{img}</a>
      <div class="fp-copy">
        <span class="eyebrow">{STAR}Official ticketing partner</span>
        <h2 id="fp-title">Tickets for the biggest shows with Mega Tickets USA.</h2>
        <p>Concerts, festivals and sports, plus hotels and rides, all in one place. When your guests want to catch a show while they are in town, Mega Tickets USA is our ticketing partner.</p>
        <a class="btn btn-gold" {link}>Visit Mega Tickets USA &rarr;</a>
      </div>
    </div>
  </div>
</section>'''


# ---------- page registry ----------
# pid -> (file, title, description)
PAGES = {
    # Titles and descriptions from the "SEO Audit and Recommendations" PDF (Dec 6, 2026)
    # Dec 16 update: Home, Services and Partners titles moved toward commercial searches.
    "home": ("index.html", "VIP Event Transportation & Ground Logistics | Pro Podium",
             "VIP event transportation and ground logistics for F1, the Super Bowl and the FIFA World Cup: airport greeters, FBO meet-and-greet and on-site coordinators."),
    "about": ("about.html", "About Pro Podium | Event Ground Operations Since 2019",
              "Since 2019, Pro Podium supports event organizers, hospitality agencies and transport companies at F1, the Super Bowl and the FIFA World Cup."),
    "services": ("services.html", "VIP Event Transportation, Greeters & Staff | Pro Podium",
                 "VIP event transportation services, on-site transportation coordinators, airport greeters, FBO meet-and-greet and corporate shuttle logistics."),
    "events": ("events.html", "Event Support: F1, Super Bowl, FIFA World Cup | Pro Podium",
               "Ground operations at F1, NASCAR, the Super Bowl, FIFA World Cup, SXSW, CES, G7 and G20 and more, across the US, Mexico, Canada and Brazil."),
}
for c in CATS:
    _t = f'{c["headline"]} | Pro Podium Events & Hospitality'
    PAGES[c["id"]] = (c["file"], _t if len(_t) <= 60 else f'{c["headline"]} | Pro Podium Events', c["intro"])
PAGES["partners"] = ("partners.html", "Event Logistics Partner for Agencies & DMCs | Pro Podium",
                     "Event transportation partner for agencies, DMCs and event-transport companies: ground operations alongside your team, with partners like Leo Limos.")
PAGES["contact"] = ("contact.html", "Contact | Pro Podium Events & Hospitality",
                    "Contact Pro Podium Events & Hospitality for executive transportation, on-site event coordination, airport greeters and group transportation.")
CAT_BY_ID = {c["id"]: c for c in CATS}

# One page per event (events/<anchor>.html), built from the same copy as the category pages.
def _detail(e, *keys):
    for k, v in e["details"]:
        if k in keys:
            return v
    return ""

def _short_when(v):
    return v.split(" — ")[0].split(" (")[0].strip()

def _short_where(v):
    return v.split(" — ")[0].strip()

def event_title(e):
    for t in (f'{e["short"]} VIP Transportation | Pro Podium Events',
              f'{e["short"]} VIP Transportation | Pro Podium',
              f'{e["short"]} | Pro Podium Events'):
        if len(t) <= 60:
            return t
    return t

def event_desc(e):
    when, where = _short_when(_detail(e, "Dates", "Date")), _short_where(_detail(e, "Location"))
    facts = ", ".join(x for x in (when, where) if x)
    base = f'VIP transportation, airport greeters and on-site coordinators for {e["short"]}'
    for d in (f'{base}: {facts}. Request a free ground plan from Pro Podium Events.' if facts else "",
              f'{base}: {facts}. Request a free ground plan.' if facts else "",
              f'{base}. Request a free ground plan from Pro Podium Events.',
              f'{base}. Request a free ground plan.'):
        if d and len(d) <= 160:
            return d
    return d

EVENT_PAGES = {}  # pid -> (category, event)
for c in CATS:
    for e in c["events"]:
        pid = "evp-" + e["anchor"]
        EVENT_PAGES[pid] = (c, e)
        PAGES[pid] = (f'events/{e["anchor"]}.html', event_title(e), event_desc(e))
EVENT_PID = {e["anchor"]: pid for pid, (c, e) in EVENT_PAGES.items()}
EVENT_BY_ANCHOR = {e["anchor"]: (c, e) for c in CATS for e in c["events"]}
CITY_BY_ID = {}
for _city in CITIES:
    CITY_BY_ID[_city["id"]] = _city
    PAGES[_city["id"]] = (_city["file"], _city["title"], _city["desc"])
EVENT_PIDS = ["events"] + [c["id"] for c in CATS] + list(EVENT_PAGES)

# ---------- shared parts ----------
def header(cur, href):
    def a(pid, text, cls=""):
        cur_attr = ' aria-current="page"' if pid == cur else ""
        return f'<a href="{href(pid)}"{cur_attr}{cls}>{text}</a>'
    sub = "".join(f'<li>{a(c["id"], c["menu"])}</li>' for c in CATS)
    sub = f'<li>{a("events", "All events")}</li>' + sub
    ev_cur = ' class="is-current"' if cur in EVENT_PIDS else ""
    return f'''<header class="site-header">
  <div class="wrap nav">
    <a class="brand" href="{href("home")}"><span class="sr-only">{NAME_HTML} home</span>{logo_inline}</a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="nav-links-{cur}">Menu</button>
    <ul class="nav-links" id="nav-links-{cur}">
      <li>{a("home", "Home")}</li>
      <li>{a("about", "About")}</li>
      <li>{a("services", "Services")}</li>
      <li class="has-sub"><a href="{href("events")}"{ev_cur}{' aria-current="page"' if cur == "events" else ""}>Events <span class="caret" aria-hidden="true"></span></a><ul class="sub" aria-label="Events">{sub}</ul></li>
      <li>{a("partners", "Partners")}</li>
      <li><a class="btn btn-gold" href="{href("contact")}"{' aria-current="page"' if cur == "contact" else ""}>{CTA_BUTTON}</a></li>
    </ul>
  </div>
</header>'''

def footer(href, sds_src):
    cats = "".join(f'<li><a href="{href(c["id"])}">{c["menu"]}</a></li>' for c in CATS)
    cities = "".join(f'<li><a href="{href(x["id"])}">{x["name"]}</a></li>' for x in CITIES)
    return f'''<footer class="site-footer">
  <div class="wrap footer-grid">
    <div>
      <a class="brand brand-stacked" href="{href("home")}"><span class="sr-only">{NAME_HTML} home</span>{logo_footer_inline}</a>
      <p><strong class="footer-tag">The Support Behind Every Great Event.</strong> {HERITAGE}</p>
    </div>
    <div>
      <h4>Explore</h4>
      <ul>
        <li><a href="{href("home")}">Home</a></li>
        <li><a href="{href("about")}">About</a></li>
        <li><a href="{href("services")}">Services</a></li>
        <li><a href="{href("partners")}">Partners</a></li>
        <li><a href="{href("contact")}">Contact</a></li>
      </ul>
    </div>
    <div>
      <h4>Events</h4>
      <ul>{cats}</ul>
      <h4 class="footer-sub">Cities</h4>
      <ul>{cities}</ul>
    </div>
    <div>
      <h4>Contact</h4>
      <ul>
        <li>{mail(EMAIL)}</li>
        <li>{tel()}</li>
      </ul>
    </div>
  </div>
  <div class="wrap footer-bottom">
    <span>&copy; 2026 {NAME_HTML}. All rights reserved.</span>
    <span>Pro Podium. Professional support, podium-level service.</span>
    <a class="sds-credit" href="https://selenadigitalsystems.com" target="_blank" rel="noopener"><span>Made by</span> <img src="{sds_src}" alt="Selena Digital Systems" width="46" height="72" loading="lazy" decoding="async"> <span>selenadigitalsystems.com</span></a>
  </div>
</footer>'''

def cta(href):
    return f'''<section class="cta">
  <div class="wrap cta-inner">
    <h2>Pro Podium. <span class="muted">Professional support, podium-level service.</span></h2>
    <a class="btn btn-ink" href="{href("contact")}">{CTA_BUTTON}</a>
  </div>
</section>'''

def page_hero(eyebrow, title, text, italic=True):
    cls = "" if italic else ' class="plain"'
    return f'''<section class="page-hero"><div class="wrap">
  <span class="eyebrow">{STAR}{eyebrow}</span>
  <h1>{title}</h1>
  <p{cls}>{text}</p>
</div></section>'''

COUNTRIES = [("United States", "USA"), ("Mexico", "MEX"), ("Canada", "CAN"), ("Brazil", "BRA")]
EVENT_TYPES = ["Corporate events", "Conferences", "Concerts", "Motorsport", "Car and motorcycle shows", "Major sporting events"]
AUDIENCES = [("Event organizers", "Every guest is welcomed, moved, and looked after without a detail missed."),
             ("Hospitality companies & agencies", "Executive and VIP transportation, airport greeters, and guest welcome for your guests."),
             ("Event-transport companies", "We don&rsquo;t compete with you. We work alongside you as an extension of your team.")]
PILLARS = [("Experience", "Supporting some of the world&rsquo;s most demanding events since 2019."),
           ("Reliability", "We know what it takes to deliver when the stakes are high."),
           ("Hospitality-first", "Every guest welcomed, moved, and looked after.")]

def services_cards(href):
    return "".join(f'''<a class="service service-link" href="{href("services", s["id"])}">{STAR}<h3>{esc(s["name"])}</h3><p>{esc(s["sub"])}</p><span class="more">Learn more &rarr;</span></a>''' for s in SERVICES)

def category_cards(href):
    out = ""
    for c in CATS:
        evs = "".join(f'<li><a href="{href(EVENT_PID[e["anchor"]])}">{esc(e["short"])}</a></li>' for e in c["events"])
        out += f'''<article class="cat-card">
  {photo(c["id"], cls="cat-photo", small=True)}
  <span class="cat-menu">{esc(c["menu"])}</span>
  <h3><a href="{href(c["id"])}">{esc(c["headline"])}</a></h3>
  <ul class="cat-events">{evs}</ul>
  <a class="more" href="{href(c["id"])}">See 2027 events &rarr;</a>
</article>'''
    return out

def partner_card():
    return f'''<article class="partner">
  <div>
    <h3>Leo Limos</h3>
    <div class="meta">Executive Transportation &nbsp;|&nbsp; Austin, TX</div>
    <p>Leo Limos has been in the market since 2009 and provides premium ground transportation for corporate clients, executives, and major events. Its fleet of Executive Sedans, Executive SUVs, and Executive Sprinter Vans is built for VIP guests, from airport transfers to full-event transportation programs.</p>
    <ul class="fleet"><li>Executive Sedans</li><li>Executive SUVs</li><li>Executive Sprinter Vans</li></ul>
  </div>
  <a class="btn btn-ink" href="https://www.leolimos.com" target="_blank" rel="noopener">Visit Leo Limos &rarr;</a>
</article>'''

# ---------- pages ----------
def stars(n):
    return f'<span class="stars" role="img" aria-label="{n} out of 5 stars">' + "".join('<span class="s on" aria-hidden="true">&#9733;</span>' if i < n else '<span class="s" aria-hidden="true">&#9733;</span>' for i in range(5)) + '</span>'

def reviews_list():
    if not REVIEWS:
        return ""  # hidden until there are real, approved reviews
    items = "".join(f"""<figure class="review">
  {stars(r["stars"])}
  <blockquote>{esc(r["text"])}</blockquote>
  <figcaption><strong>{esc(r["name"])}</strong>, {esc(r["title"])}<span class="review-event">{esc(r["event"])}</span></figcaption>
</figure>""" for r in REVIEWS)
    return f'<div class="reviews-list">{items}</div>'

def review_form():
    radios = "".join(f'<label class="rate"><input type="radio" name="rating" value="{n}"{" required" if n == 5 else ""}><span>{n} star{"s" if n > 1 else ""}</span></label>' for n in range(5, 0, -1))
    return f"""<div class="review-form-wrap" id="leave-review" hidden>
  <form class="form review-form" id="review-form" novalidate>
    <div class="form-row">
      <div class="field"><label for="r-name">Name</label><input id="r-name" name="name" autocomplete="name" required></div>
      <div class="field"><label for="r-role">Company / Role</label><input id="r-role" name="role" autocomplete="organization-title"></div>
    </div>
    <div class="field"><label for="r-event">Event</label><input id="r-event" name="event"></div>
    <fieldset class="field"><legend>Rating</legend><div class="rating">{radios}</div></fieldset>
    <div class="field"><label for="r-text">Your review</label><textarea id="r-text" name="review" required></textarea></div>
    <label class="consent"><input type="checkbox" name="consent" id="r-consent" required> {esc(REVIEW_CONSENT)}</label>
    <div><button class="btn btn-gold" type="submit">Submit review</button></div>
    <p class="form-status" id="review-status" role="status" aria-live="polite"></p>
  </form>
</div>"""

def home(href):
    line = "".join(f"<span>{t}</span>" for t in HERO_LINE)
    packages = "".join(f'<article class="service package"><span class="pkg-num">0{i+1}</span><h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for i, (t, d) in enumerate(PACKAGES))
    steps = "".join(f'<li class="step-card"><span class="step-num">{i+1}</span><p><strong>{esc(t)}</strong> {esc(d)}</p></li>' for i, (t, d) in enumerate(HOW_STEPS))
    also = "".join(f'<article class="service">{STAR}<h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for t, d in WHO_ALSO)
    evrows = "".join(f'<div class="ev-row">{photo(cid, cls="ev-thumb", small=True)}<dt><a href="{href(cid)}">{esc(label)}</a></dt><dd>{" &middot; ".join(esc(e) for e in evs)}</dd></div>' for label, cid, evs in EVENTS_HOME)
    pillars = "".join(f'<div class="pillar"><span class="num">0{i+1}</span><h3>{t}</h3><p>{d}</p></div>' for i, (t, d) in enumerate(PILLARS))
    return f'''<section class="hero">
  <div class="wrap hero-inner">
    <div class="hero-copy">
      <span class="eyebrow">{NAME_HTML}</span>
      <h1>The ground operations team <span class="accent">behind your event.</span></h1>
      <p class="hero-lead">{esc(HERO_TEXT)}</p>
      <div class="hero-actions">
        <a class="btn btn-gold" href="{href("contact")}">{CTA_BUTTON}</a>
        <a class="btn btn-ghost" href="{href("home", "events")}">See our events</a>
      </div>
    </div>
    <div class="podium" aria-hidden="true">
      <div class="step step-2">2</div>
      <div class="step step-1"><span class="star"></span>1</div>
      <div class="step step-3">3</div>
    </div>
  </div>
  <div class="facts-strip"><div class="wrap facts hero-line">{line}</div></div>
</section>

<section class="section tint" id="packages">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}Packages</span>
      <h2>{PACKAGES_TITLE}</h2>
    </div>
    <div class="services three">{packages}</div>
    <p class="pkg-note">{STAR}{PACKAGES_NOTE}</p>
  </div>
</section>

<section class="section" id="how-it-works">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}How it works</span>
      <h2>{HOW_TITLE}</h2>
    </div>
    <ol class="steps">{steps}</ol>
    <p class="steps-cta"><a class="btn btn-gold" href="{href("contact")}">Request your free ground plan</a></p>
  </div>
</section>

<section class="section tint" id="who-we-support">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}Who we support</span>
      <h2>{WHO_TITLE}</h2>
      <p>{esc(WHO_TEXT)}</p>
    </div>
    <h3 class="also-title">Also supporting</h3>
    <div class="services two">{also}</div>
  </div>
</section>

<section class="section dark" id="events">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}Events</span>
      <h2>{EVENTS_HOME_TITLE}</h2>
      <p>{esc(EVENTS_HOME_TEXT)}</p>
    </div>
    <dl class="ev-list">{evrows}</dl>
    <p class="ev-more"><a class="btn btn-ghost" href="{href("events")}">See 2027 events &rarr;</a></p>
    <p class="ev-cities">Event transportation by city: {" &middot; ".join(f'<a href="{href(x["id"])}">{x["name"]}</a>' for x in CITIES)}</p>
    <p class="disclaimer">{esc(EVENTS_DISCLAIMER)}</p>
  </div>
</section>

{featured_partner()}

<section class="section" id="reviews">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}Reviews</span>
      <h2>{REVIEWS_TITLE}</h2>
      <p>{esc(REVIEWS_TEXT)}</p>
    </div>
    {reviews_list()}
    <p><button class="btn btn-ink" type="button" id="review-toggle" aria-expanded="false" aria-controls="leave-review">Leave a review</button></p>
    {review_form()}
  </div>
</section>

<section class="section tint">
  <div class="wrap approach">
    <div class="section-head" style="margin:0"><span class="eyebrow">{STAR}Our approach</span><h2>An extension of your team.</h2></div>
    <blockquote>We don&rsquo;t compete with the companies we support. We work alongside them as an extension of their team, bringing <span class="hl">experience, reliability, and a hospitality-first mindset</span> to every event.</blockquote>
  </div>
  <div class="wrap"><div class="pillars">{pillars}</div></div>
</section>

<section class="section" id="network">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}Partners</span>
      <h2>{NETWORK_TITLE}</h2>
      <p>{esc(NETWORK_TEXT)}</p>
    </div>
    <div class="network-row">
      <p><strong>Leo Limos</strong>, our executive transportation partner in Austin, TX, has been in the market since 2009.</p>
      <a class="btn btn-ink" href="https://www.leolimos.com" target="_blank" rel="noopener">Visit Leo Limos &rarr;</a>
    </div>
  </div>
</section>

{faq_section()}

<section class="cta final-cta" id="contact-us">
  <div class="wrap cta-inner">
    <div>
      <h2>{esc(FINAL_TITLE)}</h2>
      <p class="cta-sub">{esc(FINAL_TEXT)}</p>
      <ul class="cta-lines"><li><span>Email</span> {mail(EMAIL)}</li><li><span>Phone</span> {tel()}</li></ul>
    </div>
    <a class="btn btn-ink" href="{href("contact")}">{CTA_BUTTON}</a>
  </div>
</section>'''

def faq_section():
    items = "".join(f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in FAQ)
    return f'''<section class="section tint" id="faq">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}FAQ</span>
      <h2>{FAQ_TITLE}</h2>
    </div>
    <div class="faq">{items}</div>
  </div>
</section>'''

def about(href):
    svc = "".join(f'<li>{STAR}<span><a href="{href("services", s["id"])}">{esc(s["name"])}</a></span></li>' for s in SERVICES)
    return f'''{page_hero("About us", f"About {NAME_HTML}", HERITAGE)}
<section class="section"><div class="wrap about-grid">
  <div class="prose">
    <p class="lead">{NAME_HTML} is the operational partner behind some of the world&rsquo;s most demanding events. Since 2019, we have supported event organizers, hospitality companies and agencies, and event-transport companies, making sure every guest is welcomed, moved, and looked after without a detail missed.</p>
    <p>From Formula 1 in Austin, Miami, and Las Vegas to the Super Bowl, NBA All-Star Game, PGA, Kentucky Derby, SXSW, and the FIFA World Cup, we know what it takes to deliver when the stakes are high.</p>
    <h2>What we do</h2>
    <ul>{svc}</ul>
    <h2>Where we work</h2>
    <p>Across the United States, Mexico, Canada, and Brazil, for corporate events, conferences, concerts, motorsport, car and motorcycle shows, and major sporting events.</p>
    <figure class="brand-banner"><img src="{brand_src("globe-banner-1600.webp")}" srcset="{brand_src("globe-banner-900.webp")} 900w, {brand_src("globe-banner-1600.webp")} 1600w" sizes="(max-width: 900px) 100vw, 680px" width="1600" height="901" alt="{GLOBE_ALT}" loading="lazy" decoding="async"></figure>
    <h2>Our approach</h2>
    <p>We don&rsquo;t compete with the companies we support. We work alongside them as an extension of their team, bringing experience, reliability, and a hospitality-first mindset to every event.</p>
    <p class="signoff">Pro Podium Events. The Support Behind Every Great Event.</p>
  </div>
  <aside class="aside" aria-label="At a glance">
    <img class="aside-logo" src="{brand_src("propodium-logo-stacked.svg")}" width="196" height="108" alt="{NAME_HTML}">
    <dl>
      <div><dt>Supporting events since</dt><dd>2019</dd></div>
      <div><dt>Countries</dt><dd>United States, Mexico, Canada, Brazil</dd></div>
      <div><dt>We support</dt><dd>Event organizers, hospitality companies and agencies, and event-transport companies</dd></div>
    </dl>
    <a class="btn btn-ink" href="{href("contact")}">{CTA_BUTTON}</a>
  </aside>
</div></section>
{cta(href)}'''

def services(href):
    jump = "".join(f'<li><a href="{href("services", s["id"])}">{esc(s["name"])}</a></li>' for s in SERVICES)
    blocks = ""
    for i, s in enumerate(SERVICES):
        feats = "".join(f"<li>{STAR}<span>{esc(f)}</span></li>" for f in s["features"])
        blocks += f'''<section class="section svc-block{' tint' if i % 2 == 0 else ''}" id="{s["id"]}">
  <div class="wrap svc-grid{' flip' if i % 2 else ''}">
    <div class="svc-copy">
      <span class="eyebrow">{STAR}{esc(s["name"])}</span>
      <h2>{esc(s["headline"])}</h2>
      <p class="svc-sub">{esc(s["sub"])}</p>
      <p>{esc(s["body"])}</p>
      <h3 class="feat-title">{esc(s.get("feat_title", "Key features"))}</h3>
      <ul class="features">{feats}</ul>
    </div>
    {photo(s["id"], sizes="(max-width: 900px) 100vw, 560px")}
  </div>
</section>'''
    return f'''{page_hero("Services", "Our Event Transportation &amp; Ground Logistics Services", HERITAGE)}
<nav class="jump" aria-label="Services on this page"><div class="wrap"><ul>{jump}</ul></div></nav>
{blocks}
{cta(href)}'''

def events(href):
    return f'''{page_hero("Events", EVENTS_HEADLINE, EVENTS_INTRO, italic=False)}
<section class="section tint"><div class="wrap">
  <div class="section-head"><span class="eyebrow">{STAR}2027 event deployments</span><h2>Explore by category</h2></div>
  <div class="cat-grid light">{category_cards(href)}</div>
</div></section>
{featured_partner()}
<nav class="section other-cats" aria-label="Event logistics by city"><div class="wrap">
  <span class="eyebrow">{STAR}Event logistics by city</span>
  <ul class="chips">{city_chips(href)}</ul>
</div></nav>
{cta(href)}'''

def event_inner(e, sizes="(max-width: 900px) 100vw, 760px"):
    spot = ""
    if e["spot_label"]:
        body = (f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in e["spot"])}</ul>' if isinstance(e["spot"], list)
                else f'<p>{esc(e["spot"])}</p>')
        spot = f'<div class="spotlight"><h3>{STAR}{esc(e["spot_label"])}</h3>{body}</div>'
    rows = "".join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in e["details"])
    label = "Event contacts" if len(e["contacts"]) > 1 else "Event contact"
    contacts = " ".join(mail(c) for c in e["contacts"])
    rows += f'<div><dt>{label}</dt><dd>{contacts}</dd></div>'
    med = photo(e["anchor"], sizes=sizes)
    return f'''<div class="event-grid">
    <div class="event-copy">
      <p><strong>Overview.</strong> {esc(e["overview"])}</p>
      {spot}
      {med}
    </div>
    <aside class="details">
      <h3>{esc(e["details_title"])}</h3>
      <dl>{rows}</dl>
    </aside>
  </div>'''

def event_block(e, href):
    link = href(EVENT_PID[e["anchor"]])
    return f'''<article class="event-block" id="{e["anchor"]}">
  <h2><a class="ev-title-link" href="{link}">{esc(e["title"])}</a></h2>
  {event_inner(e)}
  <p class="ev-page-link"><a class="more" href="{link}">{esc(e["short"])} event page &rarr;</a></p>
</article>'''

def category(cid):
    c = CAT_BY_ID[cid]
    def body(href):
        svcs = "".join(f'<li><a href="{href("services", SVC[n])}">{STAR}{esc(n)}</a></li>' for n in c["services"])
        jump = "".join(f'<li><a href="{href(cid, e["anchor"])}">{esc(e["short"])}</a></li>' for e in c["events"])
        others = "".join(f'<li><a href="{href(o["id"])}">{esc(o["menu"])}</a></li>' for o in CATS if o["id"] != cid)
        evs = "".join(event_block(e, href) for e in c["events"])
        return f'''{page_hero("Events &middot; " + esc(c["menu"]), esc(c["headline"]), esc(c["intro"]), italic=False)}
<nav class="jump" aria-label="Events on this page"><div class="wrap"><ul>{jump}</ul></div></nav>
<section class="section tint svc-strip"><div class="wrap">
  <h2 class="strip-title">Our Services on This Page</h2>
  <ul class="svc-chips">{svcs}</ul>
</div></section>
<section class="section events-list"><div class="wrap">{evs}</div></section>
<section class="cta cat-cta">
  <div class="wrap cta-inner">
    <div><h2>{esc(c["cta"])}</h2><p class="cta-contact">Contact: {mail(CTA_EMAIL)}</p></div>
    <a class="btn btn-ink" href="{href("contact")}">{CTA_BUTTON}</a>
  </div>
</section>
<nav class="section other-cats" aria-label="Other event categories"><div class="wrap">
  <span class="eyebrow">{STAR}More events</span>
  <ul class="chips">{others}</ul>
</div></nav>'''
    return body

def event_page(pid):
    c, e = EVENT_PAGES[pid]
    def body(href):
        when, where = _short_when(_detail(e, "Dates", "Date")), _short_where(_detail(e, "Location"))
        facts = " &middot; ".join(esc(x) for x in (when, where) if x) or esc(c["intro"])
        svcs = "".join(f'<li><a href="{href("services", SVC[n])}">{STAR}{esc(n)}</a></li>' for n in c["services"])
        sib = "".join(f'<li><a href="{href(EVENT_PID[o["anchor"]])}">{esc(o["short"])}</a></li>' for o in c["events"] if o is not e)
        return f'''<section class="page-hero"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="{href("events")}">Events</a></li><li><a href="{href(c["id"])}">{esc(c["menu"])}</a></li><li aria-current="page">{esc(e["short"])}</li></ol></nav>
  <span class="eyebrow">{STAR}Events &middot; {esc(c["menu"])}</span>
  <h1>{esc(e["title"])}</h1>
  <p class="plain">{facts}</p>
</div></section>
<section class="section events-list event-page"><div class="wrap">
  <article class="event-block" id="{e["anchor"]}">
  {event_inner(e)}
  </article>
</div></section>
<section class="section tint svc-strip"><div class="wrap">
  <h2 class="strip-title">Our services for {esc(e["short"])}</h2>
  <ul class="svc-chips">{svcs}</ul>
</div></section>
<section class="cta cat-cta">
  <div class="wrap cta-inner">
    <div><h2>{esc(c["cta"])}</h2><p class="cta-contact">Contact: {mail(CTA_EMAIL)}</p></div>
    <a class="btn btn-ink" href="{href("contact")}">{CTA_BUTTON}</a>
  </div>
</section>
<nav class="section other-cats" aria-label="More {esc(c["menu"])} events"><div class="wrap">
  <span class="eyebrow">{STAR}More {esc(c["menu"])} events</span>
  <ul class="chips">{sib}<li><a href="{href(c["id"])}">All {esc(c["menu"])} events</a></li>{"".join(f'<li><a href="{href(x["id"])}">{esc(x["name"])} event logistics</a></li>' for x in CITIES if any(a == e["anchor"] for a, _, _ in x["events"]))}<li><a href="{href("events")}">All events</a></li></ul>
</div></nav>'''
    return body

def partners(href):
    return f'''{page_hero("Partners", "Our Partners", "The support behind every great event is built on trusted relationships.")}
<section class="section tint"><div class="wrap">
  <div class="section-head"><p style="color:var(--ink);font-size:1.15rem">At {NAME_HTML}, we work alongside experienced companies that share our commitment to reliability and guest experience. Our partners help us deliver seamless events across the United States and beyond.</p><p class="partner-years">Pro Podium Events &amp; Hospitality has supported events since 2019. Leo Limos, our executive transportation partner in Austin, TX, has been in the market since 2009.</p></div>
  {partner_card()}
  <div class="partner-soon">{STAR}More partners coming soon.</div>
</div></section>
{partners_b2b(href)}
{cta(href)}'''

def contact(href, preview):
    checks = "".join(f'<label><input type="checkbox" name="services" value="{esc(s["name"])}" id="svc-{i}"> {esc(s["name"])}</label>' for i, s in enumerate(SERVICES))
    note = ("This is a preview: the form does not send messages yet." if preview
            else "Sending opens your email app with the details filled in.")
    return f'''{page_hero("Contact", "Request a free ground plan", "The Support Behind Every Great Event.")}
<section class="section"><div class="wrap contact-grid">
  <div class="contact-info">
    <h2>Planning an event?</h2>
    <p>Tell us about the event, the dates, the number of guests, and the support you need. We work across the United States, Mexico, Canada, and Brazil.</p>
    <dl class="contact-lines">
      <div><dt>Email</dt><dd>{mail(EMAIL)}</dd></div>
      <div><dt>Phone</dt><dd>{tel()}</dd></div>
    </dl>
  </div>
  <form class="form" id="contact-form" novalidate>
    <div class="form-row">
      <div class="field"><label for="f-name">Name</label><input id="f-name" name="name" autocomplete="name" required></div>
      <div class="field"><label for="f-company">Company</label><input id="f-company" name="company" autocomplete="organization"></div>
    </div>
    <div class="form-row">
      <div class="field"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
      <div class="field"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" autocomplete="tel"></div>
    </div>
    <div class="form-row">
      <div class="field"><label for="f-event">Event and city</label><input id="f-event" name="event"></div>
      <div class="field"><label for="f-dates">Dates</label><input id="f-dates" name="dates"></div>
    </div>
    <div class="form-row">
      <div class="field"><label for="f-guests">Number of guests</label><input id="f-guests" name="guests" inputmode="numeric"></div>
      <div class="field"><label for="f-airport">Airport arrivals</label><input id="f-airport" name="airport" placeholder="e.g. AUS, MIA, LAS"></div>
    </div>
    <fieldset class="field"><legend>Services needed</legend><div class="checks">{checks}</div></fieldset>
    <div class="field"><label for="f-message">Message</label><textarea id="f-message" name="message"></textarea></div>
    <div><button class="btn btn-gold" type="submit">Send request</button></div>
    <p class="form-note">{note}</p>
    <p class="form-status" id="form-status" role="status" aria-live="polite"></p>
  </form>
</div></section>'''

# ---------- Dec 16: city landing pages and partner (B2B) section ----------
def city_chips(href):
    return "".join(f'<li><a href="{href(x["id"])}">{esc(x["name"])} event transportation</a></li>' for x in CITIES)

def city_event_rows(x):
    rows = []
    for anchor, label, detail_key in x["events"]:
        c, e = EVENT_BY_ANCHOR[anchor]
        if detail_key:
            v = _detail(e, detail_key)
            when, where = v.split(" — ")[0], (v.split(" — ")[1].split(".")[0] if " — " in v else f'{x["name"]}, {x["state"]}')
        else:
            when, where = _short_when(_detail(e, "Dates", "Date")), _detail(e, "Location")
        rows.append((anchor, label or e["title"], when, where))
    return rows

def city_page(cid):
    x = CITY_BY_ID[cid]
    def body(href):
        cards = ""
        for anchor, label, when, where in city_event_rows(x):
            link = href(EVENT_PID[anchor])
            cards += f'''<article class="cat-card">
  {photo(anchor, cls="cat-photo", small=True)}
  <span class="cat-menu">{esc(when)}</span>
  <h3><a href="{link}">{esc(label)}</a></h3>
  <p>{esc(where)}</p>
  <a class="more" href="{link}">Event page &rarr;</a>
</article>'''
        places = "".join(f"<li>{STAR}<span>{esc(pl)}</span></li>" for pl in x["places"])
        others = "".join(f'<li><a href="{href(o["id"])}">{esc(o["name"])} event transportation</a></li>' for o in CITIES if o is not x)
        partner = ""
        if x["partner"]:
            partner = f'''<section class="section"><div class="wrap">
  <div class="section-head"><span class="eyebrow">{STAR}Partner in {esc(x["name"])}</span><h2>Executive transportation partner in {esc(x["name"])}, {esc(x["state"])}</h2></div>
  {partner_card()}
</div></section>'''
        return f'''<section class="page-hero"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="{href("events")}">Events</a></li><li aria-current="page">{esc(x["name"])}</li></ol></nav>
  <span class="eyebrow">{STAR}{esc(x["name"])}, {esc(x["state"])}</span>
  <h1>{esc(x["h1"])}</h1>
  <p class="plain">{esc(x["intro"])}</p>
  <p class="hero-actions"><a class="btn btn-gold" href="{href("contact")}">{CTA_BUTTON}</a></p>
</div></section>
<section class="section tint"><div class="wrap">
  <div class="section-head"><span class="eyebrow">{STAR}2027 events</span><h2>Events we support in {esc(x["name"])}</h2></div>
  <div class="cat-grid light">{cards}</div>
</div></section>
<section class="section"><div class="wrap">
  <div class="section-head"><span class="eyebrow">{STAR}Services</span><h2>Event ground logistics in {esc(x["name"])}</h2>
  <p>Every program includes a pre-event logistics plan and a post-event report.</p></div>
  <div class="services two">{services_cards(href)}</div>
</div></section>
<section class="section tint"><div class="wrap"><div class="prose city-places">
  <h2>Airports and venues we cover in {esc(x["name"])}</h2>
  <ul>{places}</ul>
</div></div></section>
{partner}
<section class="cta cat-cta">
  <div class="wrap cta-inner">
    <div><h2>Planning an event in {esc(x["name"])}?</h2><p class="cta-contact">Tell us your dates, venues and guest list, and we will send you a free ground plan.</p></div>
    <a class="btn btn-ink" href="{href("contact")}">{CTA_BUTTON}</a>
  </div>
</section>
<nav class="section other-cats" aria-label="Other cities"><div class="wrap">
  <span class="eyebrow">{STAR}More cities</span>
  <ul class="chips">{others}<li><a href="{href("events")}">All events</a></li></ul>
</div></nav>'''
    return body

def partners_b2b(href):
    blocks = "".join(f'<article class="service">{STAR}<h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for t, d in PARTNERS_B2B)
    return f'''<section class="section" id="for-agencies">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{STAR}For agencies &amp; DMCs</span>
      <h2>{esc(PARTNERS_B2B_TITLE)}</h2>
      <p>Pro Podium Events &amp; Hospitality supports event organizers, hospitality companies and agencies, and event-transport companies with VIP event transportation, airport greeters, on-site coordinators and group shuttle logistics.</p>
    </div>
    <div class="services three">{blocks}</div>
    <p class="ev-cities">Event transportation by city: {" &middot; ".join(f'<a href="{href(x["id"])}">{x["name"]}</a>' for x in CITIES)} &middot; <a href="{href("events")}">all 2027 events</a></p>
  </div>
</section>'''

BODIES = {"home": home, "about": about, "services": services, "events": events, "partners": partners}
for _c in CATS:
    BODIES[_c["id"]] = category(_c["id"])
for _pid in EVENT_PAGES:
    BODIES[_pid] = event_page(_pid)
for _cid in CITY_BY_ID:
    BODIES[_cid] = city_page(_cid)

def body_for(pid, href, preview):
    return contact(href, preview) if pid == "contact" else BODIES[pid](href)

JS_COMMON = r'''
(function () {
  document.querySelectorAll('.menu-toggle').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var list = document.getElementById(btn.getAttribute('aria-controls'));
      var open = list.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
})();
'''

JS_REVIEW_COMMON = r'''
(function () {
  var btn = document.getElementById('review-toggle');
  var wrap = document.getElementById('leave-review');
  if (!btn || !wrap) return;
  btn.addEventListener('click', function () {
    var open = wrap.hidden;
    wrap.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) { var f = document.getElementById('r-name'); if (f) f.focus(); }
  });
})();
function ppReviewCheck(form, status) {
  var rating = form.querySelector('input[name="rating"]:checked');
  if (!form.name.value.trim() || !form.review.value.trim() || !rating) {
    status.className = 'form-status error';
    status.textContent = 'Please add your name, a rating and your review.';
    return null;
  }
  if (!form.consent.checked) {
    status.className = 'form-status error';
    status.textContent = 'Please tick the box so we may display your review.';
    return null;
  }
  return rating.value;
}
'''
JS_REVIEW_SITE = r'''
(function () {
  var form = document.getElementById('review-form');
  if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var status = document.getElementById('review-status');
    var rating = ppReviewCheck(form, status);
    if (!rating) return;
    var body = 'Name: ' + form.name.value.trim() + '\nCompany / Role: ' + form.role.value + '\nEvent: ' + form.event.value +
      '\nRating: ' + rating + ' of 5\nConsent to display on the website: yes\n\n' + form.review.value;
    window.location.href = 'mailto:info@propodiumevents.com?subject=' + encodeURIComponent('Website review from ' + form.name.value.trim()) + '&body=' + encodeURIComponent(body);
    status.className = 'form-status';
    status.textContent = 'Thank you! Your review will appear on our site once approved. Your email app opens with the review ready to send.';
  });
})();
'''
JS_REVIEW_PREVIEW = r'''
(function () {
  var form = document.getElementById('review-form');
  if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var status = document.getElementById('review-status');
    if (!ppReviewCheck(form, status)) return;
    status.className = 'form-status';
    status.textContent = 'Thank you! Your review will appear on our site once approved. (Preview: nothing is sent.)';
  });
})();
'''

JS_FORM_SITE = r'''
(function () {
  var form = document.getElementById('contact-form');
  if (!form) return;
  var TO = 'info@propodiumevents.com';
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var status = document.getElementById('form-status');
    var name = form.name.value.trim(), email = form.email.value.trim();
    if (!name || !email || !form.email.checkValidity()) {
      status.className = 'form-status error';
      status.textContent = 'Please add your name and a valid email address.';
      return;
    }
    var svc = Array.prototype.slice.call(form.querySelectorAll('input[name="services"]:checked')).map(function (c) { return c.value; });
    var body = 'Name: ' + name + '\nCompany: ' + form.company.value + '\nEmail: ' + email + '\nPhone: ' + form.phone.value +
      '\nEvent and city: ' + form.event.value + '\nDates: ' + form.dates.value + '\nGuests: ' + form.guests.value + '\nAirport arrivals: ' + form.airport.value + '\nServices: ' + svc.join(', ') + '\n\n' + form.message.value;
    window.location.href = 'mailto:' + TO + '?subject=' + encodeURIComponent('Quote request from ' + name) + '&body=' + encodeURIComponent(body);
    status.className = 'form-status';
    status.textContent = 'Your email app should open with the message ready to send.';
  });
})();
'''

JS_FORM_PREVIEW = r'''
(function () {
  var form = document.getElementById('contact-form');
  if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var status = document.getElementById('form-status');
    if (!form.name.value.trim() || !form.email.value.trim() || !form.email.checkValidity()) {
      status.className = 'form-status error';
      status.textContent = 'Please add your name and a valid email address.';
      return;
    }
    status.className = 'form-status';
    status.textContent = 'Preview only: on the live site this message goes to your contact email.';
  });
})();
'''

def js_router():
    return r'''
(function () {
  var ids = ''' + json.dumps(list(PAGES.keys())) + r''';
  function show() {
    var parts = (location.hash || '#home').slice(1).split('/');
    var id = parts[0], anchor = parts[1];
    if (ids.indexOf(id) < 0) id = 'home';
    ids.forEach(function (p) { document.getElementById('page-' + p).hidden = (p !== id); });
    document.querySelectorAll('.nav-links.open').forEach(function (l) { l.classList.remove('open'); });
    var el = anchor && document.getElementById(anchor);
    if (el) el.scrollIntoView(); else window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', show);
  show();
})();
'''

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Montserrat:ital,wght@0,500;0,600;0,700;0,800;1,600;1,700&display=swap">'

ORG_ID = DOMAIN + "/#organization"
COUNTRY_LD = [{"@type": "Country", "name": n} for n, _ in [("United States", 0), ("Mexico", 0), ("Canada", 0), ("Brazil", 0)]]

def clean_path(f):
    """Public URL path for a page file: index.html -> /, about.html -> /about (Dec 16: clean URLs)."""
    return "/" if f == "index.html" else "/" + f[:-len(".html")]

def page_url(pid):
    return DOMAIN + clean_path(PAGES[pid][0])

def ld(graph):
    org = {"@type": "Organization", "@id": ORG_ID, "name": NAME, "url": DOMAIN + "/"}
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [org] + graph}) + '</script>'

def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}

def event_service_ld(c, e):
    where = _short_where(_detail(e, "Location"))
    return {"@type": "Service", "name": f'Ground operations for {e["short"]}',
            "url": page_url(EVENT_PID[e["anchor"]]), "serviceType": c["services"],
            "description": PAGES[EVENT_PID[e["anchor"]]][2], "provider": {"@id": ORG_ID},
            "areaServed": {"@type": "Place", "name": where} if where else COUNTRY_LD}

def cat_catalog(c):
    return {"@type": "OfferCatalog", "name": c["headline"], "url": page_url(c["id"]),
            "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": f'Ground operations for {e["short"]}',
                                 "url": page_url(EVENT_PID[e["anchor"]])}} for e in c["events"]]}

def page_ld(pid):
    if pid == "home":
        return jsonld()
    if pid == "services":
        return ld([{"@type": "Service", "name": s["name"], "serviceType": s["name"], "description": s["sub"],
                    "url": page_url("services") + "#" + s["id"], "provider": {"@id": ORG_ID}, "areaServed": COUNTRY_LD}
                   for s in SERVICES])
    if pid == "events":
        return ld([{"@type": "Service", "name": "Event ground operations", "url": page_url("events"),
                    "serviceType": [s["name"] for s in SERVICES], "description": PAGES["events"][2],
                    "provider": {"@id": ORG_ID}, "areaServed": COUNTRY_LD,
                    "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Events we support",
                                        "itemListElement": [cat_catalog(c) for c in CATS]}}])
    if pid in CAT_BY_ID:
        c = CAT_BY_ID[pid]
        return ld([{"@type": "Service", "name": c["headline"], "url": page_url(pid), "serviceType": c["services"],
                    "description": PAGES[pid][2], "provider": {"@id": ORG_ID}, "areaServed": COUNTRY_LD,
                    "hasOfferCatalog": cat_catalog(c)},
                   crumbs_ld([("Events", page_url("events")), (c["menu"], page_url(pid))])])
    if pid in CITY_BY_ID:
        x = CITY_BY_ID[pid]
        rows = city_event_rows(x)
        return ld([{"@type": "Service", "name": x["h1"], "url": page_url(pid), "serviceType": [s["name"] for s in SERVICES],
                    "description": x["desc"], "provider": {"@id": ORG_ID},
                    "areaServed": {"@type": "City", "name": f'{x["name"]}, {x["state"]}'}},
                   {"@type": "ItemList", "name": f'Events we support in {x["name"]}',
                    "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": label, "url": page_url(EVENT_PID[a])}
                                        for i, (a, label, _, _) in enumerate(rows)]},
                   crumbs_ld([("Events", page_url("events")), (x["name"], page_url(pid))])])
    if pid == "about":
        return ld([{"@type": "AboutPage", "url": page_url("about"), "name": PAGES["about"][1], "about": {"@id": ORG_ID}}])
    if pid == "contact":
        return ld([{"@type": "ContactPage", "url": page_url("contact"), "name": PAGES["contact"][1], "about": {"@id": ORG_ID}}])
    if pid == "partners":
        return ld([{"@type": "WebPage", "url": page_url("partners"), "name": PAGES["partners"][1], "about": {"@id": ORG_ID},
                    "mentions": {"@type": "Organization", "name": "Leo Limos", "url": "https://www.leolimos.com"}}])
    if pid in EVENT_PAGES:
        c, e = EVENT_PAGES[pid]
        return ld([event_service_ld(c, e),
                   crumbs_ld([("Events", page_url("events")), (c["menu"], page_url(c["id"])), (e["short"], page_url(pid))])])
    return ""

def jsonld():
    data = {"@context": "https://schema.org", "@type": "Organization", "@id": ORG_ID, "name": NAME,
            "url": DOMAIN + "/", "logo": DOMAIN + "/assets/img/propodium-logo-stacked.png",
            "slogan": "The Support Behind Every Great Event.", "foundingDate": "2019",
            "description": PAGES["home"][2],
            "email": EMAIL, "telephone": "+1-737-202-7261", "areaServed": COUNTRY_LD,
            "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "email": EMAIL, "telephone": "+1-737-202-7261",
                             "areaServed": ["US", "MX", "CA", "BR"], "availableLanguage": ["English"]},
            "knowsAbout": ["VIP event transportation", "Event ground logistics", "Airport greeters", "FBO meet-and-greet",
                           "On-site event coordination", "Group shuttle logistics"]}
    site = {"@context": "https://schema.org", "@type": "WebSite", "@id": DOMAIN + "/#website", "name": NAME, "url": DOMAIN + "/",
            "publisher": {"@id": ORG_ID}}
    faq = {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return ('<script type="application/ld+json">' + json.dumps(data) + '</script>\n'
            '<script type="application/ld+json">' + json.dumps(site) + '</script>\n'
            '<script type="application/ld+json">' + json.dumps(faq) + '</script>')

def site_href(depth, cur=None, clean=True):
    pre = "../" * depth
    def href(pid, anchor=None):
        if pid == cur and anchor:
            return "#" + anchor
        f = PAGES[pid][0]
        if clean:
            url = clean_path(f)
        else:
            url = (pre or "./") if f == "index.html" else pre + f
        return url + ("#" + anchor if anchor else "")
    return href

def a(s): return s.replace("&", "&amp;")

def build_site(SITE=SITE, clean=True):
    if os.path.exists(SITE): shutil.rmtree(SITE)
    for d in ["assets/css", "assets/js", "assets/img", "events"]:
        os.makedirs(os.path.join(SITE, d))
    shutil.copy(os.path.join(BASE, "style.css"), os.path.join(SITE, "assets", "css", "style.css"))
    open(os.path.join(SITE, "assets", "js", "main.js"), "w").write(JS_COMMON + JS_REVIEW_COMMON + JS_FORM_SITE + JS_REVIEW_SITE)
    open(os.path.join(SITE, "assets", "img", "propodium-logo.svg"), "w").write(logo_light)
    open(os.path.join(SITE, "assets", "img", "propodium-logo-dark-bg.svg"), "w").write(logo_dark)
    open(os.path.join(SITE, "assets", "img", "propodium-logo-stacked.svg"), "w").write(logo_stacked)
    open(os.path.join(SITE, "assets", "img", "propodium-logo-stacked-dark-bg.svg"), "w").write(logo_stacked_dark)
    for src, dst in [("globe-banner-900.webp", "globe-banner-900.webp"), ("globe-banner-1600.webp", "globe-banner-1600.webp"),
                     ("logo-stacked-600.png", "propodium-logo-stacked.png"), ("og-image.jpg", "og-image.jpg")]:
        shutil.copy(os.path.join(BRAND, src), os.path.join(SITE, "assets", "img", dst))
    open(os.path.join(SITE, "favicon.svg"), "w").write(icon_svg)
    shutil.copy(SDS_SYMBOL, os.path.join(SITE, "assets", "img", "sds-symbol.png"))
    os.makedirs(os.path.join(SITE, "assets", "img", "partners"))
    for w in (640, 1200):
        shutil.copy(os.path.join(PARTNER_DIR, f"mega-tickets-usa-{w}.webp"), os.path.join(SITE, "assets", "img", "partners"))
    os.makedirs(os.path.join(SITE, "assets", "img", "photos"))
    for key in PHOTOS:
        for w in (640, 1200):
            shutil.copy(os.path.join(PHOTO_DIR, f"{key}-{w}.webp"), os.path.join(SITE, "assets", "img", "photos"))
    for src, dst in [("icon-32.png", "favicon-32.png"), ("icon-180.png", "apple-touch-icon.png"),
                     ("icon-512.png", "assets/img/propodium-icon-512.png")]:
        shutil.copy(os.path.join(IN, src), os.path.join(SITE, dst))
    for pid, (f, title, desc) in PAGES.items():
        depth = f.count("/")
        pre = "../" * depth
        href = site_href(depth, pid, clean)
        IMG["pre"], IMG["inline"] = pre, False
        url = page_url(pid)
        html = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{GA_TAG}
{CLARITY_TAG}
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{a(title)}</title>
<meta name="description" content="{a(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#0A1C21">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME_HTML}">
<meta property="og:title" content="{a(title)}">
<meta property="og:description" content="{a(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{DOMAIN}/assets/img/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="628">
<meta property="og:image:alt" content="{GLOBE_ALT}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{pre}favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{pre}apple-touch-icon.png">
<link rel="manifest" href="{pre}site.webmanifest">
{FONTS}
<link rel="stylesheet" href="{pre}assets/css/style.css">
{page_ld(pid)}
</head>
<body>
<a class="sr-only" href="#main">Skip to content</a>
{header(pid, href)}
<main id="main">
{body_for(pid, href, False)}
</main>
{footer(href, pre + "assets/img/sds-symbol.png")}
<script src="{pre}assets/js/main.js"></script>
</body>
</html>
'''
        os.makedirs(os.path.dirname(os.path.join(SITE, f)), exist_ok=True)
        open(os.path.join(SITE, f), "w").write(html)
    open(os.path.join(SITE, f"{INDEXNOW_KEY}.txt"), "w").write(INDEXNOW_KEY)
    open(os.path.join(SITE, "llms.txt"), "w").write(llms_txt())
    open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    urls = "".join(f"  <url><loc>{page_url(pid)}</loc></url>\n" for pid in PAGES)
    open(os.path.join(SITE, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    open(os.path.join(SITE, "site.webmanifest"), "w").write(json.dumps({
        "name": NAME, "short_name": "Pro Podium", "start_url": "/", "display": "browser",
        "background_color": "#0A1C21", "theme_color": "#0A1C21",
        "icons": [{"src": "/assets/img/propodium-icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}]}, indent=2))

def llms_txt():
    page = page_url
    lines = [f"# {NAME}", "", f"> {PAGES['home'][2]}", "",
             HERITAGE + f" Contact: {EMAIL}, {PHONE}.", "", "## Services", ""]
    lines += [f"- [{s['name']}]({page('services')}#{s['id']}): {s['sub']}" for s in SERVICES]
    lines += ["", "## Events", "", f"- [All events]({page('events')}): {EVENTS_INTRO}"]
    lines += [f"- [{c['headline']}]({page_url(c['id'])}): {c['intro']}" for c in CATS]
    lines += ["", "## Event logistics by city", ""]
    lines += [f"- [{x['h1']}]({page_url(x['id'])}): {x['desc']}" for x in CITIES]
    lines += ["", "## Event pages", ""]
    lines += [f"- [{e['title']}]({page_url(pid)}): {PAGES[pid][2]}" for pid, (c, e) in EVENT_PAGES.items()]
    lines += ["", "## FAQ", ""]
    lines += [f"- {q} {a}" for q, a in FAQ]
    lines += ["", "## Company", "", f"- [About]({page('about')}): {PAGES['about'][2]}",
              f"- [Partners]({page('partners')}): {PAGES['partners'][2]}",
              f"- [Contact]({page('contact')}): {PAGES['contact'][2]}", ""]
    return "\n".join(lines)

def build_preview():
    href = lambda p, anchor=None: "#" + p + ("/" + anchor if anchor else "")
    css = open(os.path.join(BASE, "style.css")).read()
    fav = "data:image/svg+xml;base64," + base64.b64encode(icon_svg.encode()).decode()
    sds = "data:image/png;base64," + base64.b64encode(open(SDS_SYMBOL, "rb").read()).decode()
    pages = ""
    IMG["pre"], IMG["inline"] = "", True
    for pid in PAGES:
        pages += f'<div id="page-{pid}" class="page"{" hidden" if pid != "home" else ""}>\n{header(pid, href)}\n<main>\n{body_for(pid, href, True)}\n</main>\n{footer(href, sds)}\n</div>\n'
    html = f'''<!DOCTYPE html>
<title>Pro Podium Events Site</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="description" content="{a(PAGES["home"][2])}">
<link rel="icon" href="{fav}">
{FONTS}
<style>
{css}
</style>
{pages}
<script>{JS_COMMON}{JS_REVIEW_COMMON}{JS_FORM_PREVIEW}{JS_REVIEW_PREVIEW}{js_router()}</script>
'''
    open(os.path.join(OUT, "preview.html"), "w").write(html)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build_site(); build_preview()
    build_site(os.path.join(OUT, "test-html-links"), clean=False)
    print("ok")
