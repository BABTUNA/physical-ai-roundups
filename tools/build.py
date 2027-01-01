#!/usr/bin/env python3
"""Physical AI Roundups static site builder (stdlib only). Run from the repo root:  python3 tools/build.py

Input : data/<kind>-<YYYY-MM-DD>.json   kinds: research, news, viral (daily: Mon/Wed/Fri); research-recap, chronicle, viral-recap (weekly, Fridays)
Output: <YYYY-MM-DD>/<kind>.html         one page ("paper") per kind and date
        <YYYY-MM-DD>/index.html          date landing page with a card per paper that exists
        index.html                       home: dates newest first
        research/<date>.html, news/<date>.html   redirect stubs for the old URLs (LEGACY_DATES only)
One-off "idea vault" pages (not part of any date folder): data/ideas/<slug>.json (kind "ideas") -> ideas/<slug>.html,
linked from the home page under "Idea vaults". Kept in a subfolder so the data/*.json glob above never sees them.
Archive papers (quarterly and monthly summaries): data/archive/<kind>-<period>.json, kind in research/news/viral,
period "YYYY-Qn" (quarter) or "YYYY-MM" (month) -> archive/<period>/<kind>.html, archive/<period>/index.html, archive/index.html.
Linked from a banner at the top of the home page. See README "Recipe: archive papers".
Standing section (not a dated paper): data/sim-demos.json (kind "sim-demos") -> sim-demos/index.html.
Skipped by the data/*.json daily-paper loop so existing kinds stay unchanged. Linked from a home-page banner
next to the Archive one and from the shared topbar (home, papers, archive, idea vaults).
"""
import json, glob, os, re, html
from urllib.parse import urlparse

SITE = os.environ.get("SITE_URL", "https://babtuna.github.io/physical-ai-roundups").rstrip("/")
KINDS = {  # file kind -> (paper name, kicker, landing blurb)
    "research": ("Research Daily", "Papers & technical launches by field", "Papers, repos and technical launches, ranked by HF upvotes, GitHub stars and X engagement."),
    "news": ("News Daily", "Funding · Autonomous vehicles · Robotics labs · Policy", "Funding with a full ledger, autonomous vehicles, robotics labs and policy, defense & security."),
    "viral": ("Viral & Project Ideas", "Maker builds · Viral posts · Ideas · Videos", "Maker builds, what went viral by platform (with real engagement counts), project ideas and videos."),
    "research-recap": ("Research Weekly Recap", "The week's papers, ranked", "Friday recap of the week's most important papers and launches."),
    "chronicle": ("Weekly Chronicle", "The week in Physical AI", "Friday chronicle of the week's biggest Physical AI stories."),
    "viral-recap": ("Viral & Project Ideas Weekly Recap", "Top 5 viral · Best builds · Ideas · Top videos", "Friday recap of the week's most viral posts, best maker builds, ideas for Latent Worlds DevRel and top videos."),
}
ORDER = list(KINDS)
DAILY = ("research", "news", "viral")
WEEKLY = ("research-recap", "chronicle", "viral-recap")   # Friday weekly recaps: shown below a tear-off line on the date landing page
REDIRECT_DATES = {"2026-12-03": "2026-12-04"}   # retired dates: /<old>/..., research/<old>.html and news/<old>.html redirect to the new date
LEGACY_DATES = {"2026-12-02", "2026-12-03"}   # old /research/<date>.html and /news/<date>.html URLs
SANS = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"
e = lambda s: html.escape(s or "", quote=True)
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def head(title, desc, og_image, url, root, og_type="article", extra=""):
    img = f'<meta property="og:image" content="{e(og_image)}"><meta name="twitter:image" content="{e(og_image)}">' if og_image else ""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">{extra}
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="Physical AI Roundups">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
{img}<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}"><link rel="stylesheet" href="{root}assets/style.css"></head><body><div class="wrap">'''

def nav_left(root):
    """Shared masthead nav: home, archive, sim demos. `root` is the relative prefix ('' on home, '../' one level down, '../../' under archive/<period>/)."""
    return (f'<a href="{root}index.html">Physical AI Roundups</a> · '
            f'<a href="{root}archive/index.html">Archive</a> · '
            f'<a href="{root}sim-demos/index.html">Sim Demos</a>')

def topbar(root, date=None, label=None):
    mid = f'<a href="{root}{date}/index.html">{e(label)} edition</a>' if date else "Latent Worlds DevRel"
    return f'<div class="topbar"><span>{nav_left(root)}</span><span>{mid}</span></div>'

def img(src, alt, cap, cls=""):
    if not src: return ""
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure class="{cls}" style="margin:0"><img src="{e(src)}" alt="{e(alt)}" loading="lazy" referrerpolicy="no-referrer" onerror="this.closest(\'figure\').style.display=\'none\'">{c}</figure>'

def badges(bs):
    # each badge: [label, url] or [label, url, kind]; kind picks the colour (hf, gh, x, hn, rd, yt, li, code, cite, read)
    if not bs: return ""
    out = []
    for b in bs:
        label, url = b[0], b[1] if len(b) > 1 else ""
        k = b[2] if len(b) > 2 else "x"
        out.append(f'<a class="badge b-{e(k)}" href="{e(url)}">{e(label)}</a>' if url else f'<span class="badge b-{e(k)}">{e(label)}</span>')
    return f'<div class="badges">{"".join(out)}</div>'

def refs_html(refs): return " · ".join(f'<a href="{e(u)}">{e(l)}</a>' for l, u in refs or [])

def card(it):
    t = f'<a href="{e(it["url"])}">{e(it["title"])}</a>' if it.get("url") else e(it["title"])
    tags = "".join(f'<span class="tag">{e(x)}</span>' for x in it.get("tags", []))
    refs = refs_html(it.get("refs"))
    stat = f'<div class="stat">{e(it["stat"])}</div>' if it.get("stat") else ""
    return f'''<article class="card">{img(it.get("img"), it.get("img_alt"), it.get("caption"))}
<h3>{t}</h3>{badges(it.get("badges"))}<p>{it["body"]}</p>{stat}
<div class="byline">{e(it.get("byline",""))}</div>{f'<div class="refs">{refs}</div>' if refs else ""}<div class="tags">{tags}</div></article>'''

LEDGER_COLS = [("company", "Company"), ("location", "Location"), ("what", "What it does"), ("amount", "Amount"), ("stage", "Stage"),
               ("status", "Status"), ("counted", "In total?"), ("investors", "Investors"), ("source", "Source")]
def ledger(L):
    rows = L["rows"]
    o = []
    if L.get("heading"): o.append(f'<h3 class="subhead" id="ledger">{e(L["heading"])}</h3>')
    if rows and isinstance(rows[0], dict):
        cols = [LEDGER_COLS[0], ("date", "Date")] + LEDGER_COLS[1:] if L.get("show_date") else LEDGER_COLS
        o.append('<div class="table-wrap"><table class="ledger"><thead><tr>' + "".join(f"<th>{c}</th>" for _, c in cols) + "</tr></thead><tbody>")
        for r in rows:
            cells = []
            for k, _ in cols:
                v = r.get(k, "")
                if k == "company": v = f'<a href="{e(r["company_url"])}">{e(v)}</a>' if r.get("company_url") else e(v)
                elif k == "location": v = f'<a href="{e(r["location_url"])}">{e(v)}</a>' if r.get("location_url") else e(v)
                elif k == "source": v = f'<a href="{e(r["source_url"])}">{e(v)}</a>'
                elif k == "counted": v = f'<span class="{"yes" if v.lower().startswith("yes") else "no"}">{e(v)}</span>'
                else: v = e(v)
                cells.append(f"<td>{v}</td>")
            o.append("<tr>" + "".join(cells) + "</tr>")
        ncol = len(cols)
    else:  # legacy 8-column rows: [co, co_url, amount, round, investors, date, src_label, src_url]
        hdr = ["Company", "Amount", "Round", "Investors", "Date", "Source"]
        o.append('<div class="table-wrap"><table class="ledger"><thead><tr>' + "".join(f"<th>{c}</th>" for c in hdr) + "</tr></thead><tbody>")
        for co, cu, amt, rnd, inv, d, sl, su in rows:
            o.append(f'<tr><td><a href="{e(cu)}">{e(co)}</a></td><td>{e(amt)}</td><td>{e(rnd)}</td><td>{e(inv)}</td><td>{e(d)}</td><td><a href="{e(su)}">{e(sl)}</a></td></tr>')
        ncol = len(hdr)
    o.append("</tbody>")
    if L.get("total"): o.append(f'<tfoot><tr><td colspan="{ncol}">{L["total"]}</td></tr></tfoot>')
    o.append("</table></div>")
    if L.get("after"): o.append(f'<p class="small">{L["after"]}</p>')
    return "".join(o)

def sources(body_html):
    seen, by = set(), {}
    for u in re.findall(r'href="(https?://[^"]+)"', body_html):
        u = html.unescape(u)
        if u in seen or u.startswith(SITE): continue
        seen.add(u)
        d = urlparse(u).netloc.lower().removeprefix("www.").removeprefix("m.")
        by.setdefault(d, []).append(u)
    if not by: return ""
    li = []
    for d in sorted(by):
        links = " ".join(f'<a href="{e(u)}">{i}</a>' for i, u in enumerate(by[d], 1))
        li.append(f'<li><b>{e(d)}</b> {links}</li>')
    return f'<details class="sources" open><summary>Sources used ({len(seen)} links, {len(by)} sites)</summary><ul>{"".join(li)}</ul></details>'

def render(ed):
    kind, date = ed["kind"], ed["date"]
    name, kicker, _ = KINDS[kind]
    url = f"{SITE}/{date}/{kind}.html"
    o = [head(ed["title"], ed["description"], ed.get("og_image"), url, "../"), topbar("../", date, ed["date_label"])]
    o.append(f'<header class="masthead"><div class="kicker">{e(kicker)}</div><h1><a href="index.html">Physical AI {e(name)}</a></h1><div class="dateline">{e(ed["date_label"])}</div></header>')
    toc = ([("Top 3", "top3")] if ed.get("top3") else []) + [(s["heading"], slug(s["heading"])) for s in ed["sections"]]
    o.append('<nav class="toc">' + "".join(f'<a href="#{i}">{e(t)}</a>' for t, i in toc) + "</nav>")
    body = []
    if ed.get("lede"): body.append(f'<div class="lede">{ed["lede"]}</div>')
    if ed.get("top3"):
        body.append(f'<h2 class="section" id="top3">{e(ed.get("top3_heading", "Top 3 today"))}</h2><div class="top3">')
        for n, t in enumerate(ed["top3"], 1):
            body.append(f'<div class="t"><div class="n">{n}</div><h3><a href="{e(t["url"])}">{e(t["title"])}</a></h3>{badges(t.get("badges"))}<p>{t["body"]}</p><div class="tbyline">{refs_html(t.get("refs"))}{" · " + e(t["meta"]) if t.get("meta") else ""}</div></div>')
        body.append("</div>")
    for s in ed["sections"]:
        body.append(f'<h2 class="section" id="{slug(s["heading"])}">{e(s["heading"])}{f'<small>{len(s["items"])} items</small>' if s["items"] else ""}</h2>')
        if s.get("notes"): body.append('<ul class="notes">' + "".join(f"<li>{n}</li>" for n in s["notes"]) + "</ul>")
        if s.get("intro"): body.append(f'<p class="intro">{s["intro"]}</p>')
        if s["items"]: body.append('<div class="grid">' + "".join(card(i) for i in s["items"]) + "</div>")
        if s.get("ledger"): body.append(ledger(s["ledger"]))
    b = "\n".join(body)
    o.append(b)
    o.append(f'<footer><p>{ed["footer"]}</p>{sources(b)}<p><a href="index.html">← {e(ed["date_label"])} edition</a> · <a href="../index.html">All dates</a></p></footer></div></body></html>')
    os.makedirs(date, exist_ok=True)
    open(f"{date}/{kind}.html", "w", encoding="utf-8").write("\n".join(o))

def render_ideas(ed):
    """One-off idea-vault page: ideas/<slug>.html (kind "ideas"). Independent of date folders and landing pages."""
    slg = ed["slug"]
    url = f"{SITE}/ideas/{slg}.html"
    o = [head(ed["title"], ed["description"], ed.get("og_image"), url, "../", extra='<link rel="stylesheet" href="../assets/ideas.css">'),
         f'<div class="topbar"><span>{nav_left("../")}</span><span>Idea vault · Latent Worlds DevRel</span></div>']
    o.append(f'<header class="masthead"><div class="kicker">Simulation · Hardware builds · Borrowable posts</div><h1><a href="{slg}.html">{e(ed["title"])}</a></h1><div class="dateline">{e(ed["date_label"])}</div></header>')
    toc = ([(ed.get("top10_heading", "Top 10"), "top10")] if ed.get("top10") else []) + [(s["heading"], slug(s["heading"])) for s in ed["sections"]]
    o.append('<nav class="toc">' + "".join(f'<a href="#{i}">{e(t)}</a>' for t, i in toc) + "</nav>")
    body = []
    if ed.get("lede"): body.append(f'<div class="lede">{ed["lede"]}</div>')
    if ed.get("top10"):
        body.append(f'<h2 class="section" id="top10">{e(ed.get("top10_heading", "Top 10"))}</h2><ol class="top10">')
        for t in ed["top10"]:
            body.append(f'<li><h3>{e(t["title"])}</h3><p>{t["body"]}</p></li>')
        body.append("</ol>")
    for s in ed["sections"]:
        body.append(f'<h2 class="section" id="{slug(s["heading"])}">{e(s["heading"])}{f'<small>{len(s["items"])} items</small>' if s["items"] else ""}</h2>')
        if s.get("intro"): body.append(f'<p class="intro">{s["intro"]}</p>')
        if s.get("notes"): body.append('<ul class="notes">' + "".join(f"<li>{n}</li>" for n in s["notes"]) + "</ul>")
        if s["items"]: body.append('<div class="grid">' + "".join(card(i) for i in s["items"]) + "</div>")
    b = "\n".join(body)
    o.append(b)
    o.append(f'<footer><p>{ed["footer"]}</p>{sources(b)}<p><a href="../index.html">← All dates</a></p></footer></div></body></html>')
    os.makedirs("ideas", exist_ok=True)
    open(f"ideas/{slg}.html", "w", encoding="utf-8").write("\n".join(o))

def count_items(ed): return sum(len(s.get("items", [])) + sum(len(g["items"]) for g in s.get("groups", [])) for s in ed["sections"])

def paper_card(x, weekly=False):
    n, _, blurb = KINDS[x["kind"]]
    badge = '<span class="wkbadge">Weekly</span>' if weekly else ""
    return f'<a class="paper{" weekly" if weekly else ""}" href="{x["kind"]}.html">{img(x.get("og_image"), n, "")}<div class="pk">{badge}{e(n)}</div><h3>{e(x["title"])}</h3><p>{e(x["description"])}</p><div class="pm">{count_items(x)} items · {e(blurb)}</div></a>'

def landing(date, eds):
    eds = sorted(eds, key=lambda x: ORDER.index(x["kind"]))
    label = eds[0]["date_label"]
    lead = next((x for x in eds if x.get("og_image")), eds[0])
    desc = f"Physical AI Roundups for {label}: " + ", ".join(KINDS[x["kind"]][0] for x in eds) + "."
    daily = [x for x in eds if x["kind"] not in WEEKLY]
    weekly = [x for x in eds if x["kind"] in WEEKLY]
    o = [head(f"Physical AI Roundups · {label}", desc, lead.get("og_image"), f"{SITE}/{date}/", "../", "website"), topbar("../")]
    o.append(f'<header class="masthead"><div class="kicker">{len(eds)} papers</div><h1><a href="index.html">{e(label)}</a></h1><div class="dateline">Physical AI Roundups for Latent Worlds DevRel</div></header>')
    if weekly:
        o.append('<h2 class="tier">Daily papers</h2>')
    o.append('<div class="papers">' + "".join(paper_card(x) for x in daily) + "</div>")
    if weekly:   # Fridays: tear-off line, then the weekly recaps
        o.append('<div class="tearoff" role="separator"><span>✂ Weekly recaps</span></div>')
        o.append('<p class="tiernote">The week in review: Monday to Friday, ranked and condensed. Not today\'s news.</p>')
        o.append('<div class="papers weeklygrid">' + "".join(paper_card(x, True) for x in weekly) + "</div>")
    o.append('<footer><a href="../index.html">← All dates</a></footer></div></body></html>')
    open(f"{date}/index.html", "w", encoding="utf-8").write("\n".join(o))

def home(by_date, vaults=(), by_period=None, sim_demos=None):
    dates = sorted(by_date, reverse=True)
    latest = sorted(by_date[dates[0]], key=lambda x: ORDER.index(x["kind"]))
    og = next((x.get("og_image") for x in latest if x.get("og_image")), None)
    desc = "Daily Physical AI research, news, and viral & project-ideas papers for Latent Worlds DevRel. Newest: " + latest[0]["date_label"]
    o = [head("Physical AI Roundups", desc, og, SITE + "/", "", "website"), topbar("")]
    o.append('<header class="masthead"><div class="kicker">Papers · Launches · News · Funding · Viral</div><h1><a href="index.html">Physical AI Roundups</a></h1><div class="dateline">One folder per day, newest first</div></header>')
    if by_period:   # prominent archive banner
        ps = sorted(by_period, reverse=True)
        o.append('<a class="archbanner" href="archive/index.html"><span class="wkbadge archbadge">Archive</span> <b>The Archive: every quarter and month of 2026, summarized</b><span>' + str(len(by_period)) + (' period' if len(by_period) == 1 else ' periods') + ' · Research, News and Viral &amp; Project Ideas →</span></a>')
    if sim_demos:
        n = sum(len(t["posts"]) for c in sim_demos["categories"] for t in c["tools"])
        o.append('<a class="archbanner simbanner" href="sim-demos/index.html"><span class="wkbadge simbadge">Sim Demos</span> <b>' + e(sim_demos["title"]) + '</b><span>' + str(n) + ' real X posts, grouped by simulator, sorted by views →</span></a>')
    o.append('<ul class="editions">')
    for d in dates:
        eds = sorted(by_date[d], key=lambda x: ORDER.index(x["kind"]))
        lk = lambda xs: " · ".join(f'<a href="{d}/{x["kind"]}.html">{e(KINDS[x["kind"]][0])}</a>' for x in xs)
        links = lk([x for x in eds if x["kind"] not in WEEKLY])
        wk = [x for x in eds if x["kind"] in WEEKLY]
        if wk: links += f' <span class="wkbadge">Weekly</span> {lk(wk)}'
        o.append(f'<li><div class="d">{e(eds[0]["date_label"])}</div><a class="t" href="{d}/index.html">{e(eds[0]["date_label"])} edition</a><div class="pl">{links}</div></li>')
    o.append("</ul>")
    if vaults:  # one-off idea vaults, listed under the dates
        o.append('<h2 class="section" id="idea-vaults">Idea vaults</h2><ul class="editions">')
        for v in vaults:
            o.append(f'<li><div class="d">{e(v["date_label"])}</div><a class="t" href="ideas/{e(v["slug"])}.html">{e(v["title"])}</a><div class="pl">{e(v["description"])}</div></li>')
        o.append("</ul>")
    o.append("<footer>Static site on GitHub Pages. Every reference in each paper links to its source.</footer></div></body></html>")
    open("index.html", "w", encoding="utf-8").write("\n".join(o))

def stub(ed):
    kind, date = ed["kind"], ed["date"]
    target = f"../{date}/{kind}.html"
    new_url = f"{SITE}/{date}/{kind}.html"
    o = [head(ed["title"], ed["description"], ed.get("og_image"), new_url, "../", extra=f'<meta http-equiv="refresh" content="0; url={target}"><meta name="robots" content="noindex">')]
    o.append(f'<p style="padding:40px 0">This page moved to <a href="{target}">{e(new_url)}</a>.</p></div></body></html>')
    os.makedirs(kind, exist_ok=True)
    open(f"{kind}/{date}.html", "w", encoding="utf-8").write("\n".join(o))

def stub_to(path, target, title, new_url):
    """Write a meta-refresh redirect page at `path` pointing (relative) at `target`."""
    root = "../" * path.count("/")
    o = [head(title, "This page moved.", None, new_url, root, extra=f'<meta http-equiv="refresh" content="0; url={target}"><meta name="robots" content="noindex">')]
    o.append(f'<p style="padding:40px 0">This page moved to <a href="{target}">{e(new_url)}</a>.</p></div></body></html>')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(o))

def redirects(by_date):
    """Retired dates (REDIRECT_DATES): keep every old URL alive by redirecting it to the same paper on the new date."""
    for old, new in REDIRECT_DATES.items():
        if new not in by_date or old in by_date: continue
        have = {x["kind"] for x in by_date[new]}
        stub_to(f"{old}/index.html", f"../{new}/index.html", "Physical AI Roundups", f"{SITE}/{new}/")
        for k in KINDS:
            if k in have:
                stub_to(f"{old}/{k}.html", f"../{new}/{k}.html", KINDS[k][0], f"{SITE}/{new}/{k}.html")
        for k in ("research", "news"):   # legacy v1 URLs
            if k in have: stub_to(f"{k}/{old}.html", f"../{new}/{k}.html", KINDS[k][0], f"{SITE}/{new}/{k}.html")

# ---------------------------------------------------------------- archive (quarterly + monthly summaries)
ARCH = {"research": ("Research", "Papers & technical launches by field"),
        "news": ("News", "Funding · Autonomous vehicles · Robotics labs · Policy"),
        "viral": ("Viral & Project Ideas", "Maker builds · Viral posts · Ideas · Videos")}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
def period_info(p):
    """'2026-Q1' -> ('quarter', 'Q1 2026', 'January–March 2026', ['2026-01','2026-02','2026-03']); '2026-01' -> ('month', ...)."""
    y, r = p.split("-")
    if r.startswith("Q"):
        q = int(r[1]); ms = [3 * (q - 1) + i for i in (1, 2, 3)]
        return "quarter", f"Q{q} {y}", f"{MONTHS[ms[0]-1]}–{MONTHS[ms[-1]-1]} {y}", [f"{y}-{m:02d}" for m in ms]
    m = int(r)
    return "month", f"{MONTHS[m-1]} {y}", f"{MONTHS[m-1]} {y}", [p]

def arch_editions(period, by_date):
    """Links to every dated edition that falls in the period (auto, from the date folders)."""
    _, _, _, months = period_info(period)
    ds = sorted(d for d in by_date if d[:7] in months)
    if not ds: return ""
    li = []
    for d in ds:
        eds = sorted(by_date[d], key=lambda x: ORDER.index(x["kind"]))
        li.append(f'<li><b>{e(eds[0]["date_label"])}</b>: ' + " · ".join(f'<a href="../../{d}/{x["kind"]}.html">{e(KINDS[x["kind"]][0])}</a>' for x in eds) + "</li>")
    return f'<details class="sources arch-eds" open><summary>Editions in this period ({len(ds)} dates)</summary><ul>{"".join(li)}</ul></details>'

def arch_section(s):
    o = []
    n = len(s.get("items", [])) + sum(len(g["items"]) for g in s.get("groups", []))
    o.append(f'<h2 class="section" id="{slug(s["heading"])}">{e(s["heading"])}{f"<small>{n} items</small>" if n else ""}</h2>')
    if s.get("intro"): o.append(f'<p class="intro">{s["intro"]}</p>')
    if s.get("notes"): o.append('<ul class="notes">' + "".join(f"<li>{x}</li>" for x in s["notes"]) + "</ul>")
    if s.get("items"): o.append('<div class="grid">' + "".join(card(i) for i in s["items"]) + "</div>")
    for g in s.get("groups", []):   # month-by-month (or platform) subheads inside a section
        o.append(f'<h3 class="subhead">{e(g["subhead"])}</h3>')
        if g.get("intro"): o.append(f'<p class="intro">{g["intro"]}</p>')
        o.append('<div class="grid">' + "".join(card(i) for i in g["items"]) + "</div>")
    if s.get("ledger"): o.append(ledger(s["ledger"]))
    return "\n".join(o)

def render_archive(ed, by_date):
    kind, period = ed["kind"], ed["period"]
    ptype, plabel, prange, _ = period_info(period)
    name, kicker = ARCH[kind]
    url = f"{SITE}/archive/{period}/{kind}.html"
    tag = "Quarterly" if ptype == "quarter" else "Monthly"
    o = [head(ed["title"], ed["description"], ed.get("og_image"), url, "../../"),
         f'<div class="topbar"><span>{nav_left("../../")}</span><span><a href="../index.html">Archive</a> · <a href="index.html">{e(plabel)}</a></span></div>']
    o.append(f'<header class="masthead"><div class="kicker"><span class="wkbadge archbadge">{tag} archive</span> {e(kicker)}</div><h1><a href="index.html">Physical AI {e(name)} · {e(plabel)}</a></h1><div class="dateline">{e(ed.get("period_label", prange))}</div></header>')
    if ed.get("status_note"): o.append(f'<div class="archnote">{ed["status_note"]}</div>')
    th = ed.get("top10_heading", f"Top 10 of the {ptype}")
    toc = ([(th, "top10")] if ed.get("top10") else []) + ([("Timeline", "timeline")] if ed.get("timeline") else []) + [(s["heading"], slug(s["heading"])) for s in ed["sections"]]
    o.append('<nav class="toc">' + "".join(f'<a href="#{i}">{e(t)}</a>' for t, i in toc) + "</nav>")
    body = []
    if ed.get("lede"): body.append(f'<div class="lede">{ed["lede"]}</div>')
    if ed.get("top10"):
        body.append(f'<h2 class="section" id="top10">{e(th)}</h2><div class="top3 top10">')
        for n, t in enumerate(ed["top10"], 1):
            body.append(f'<div class="t"><div class="n">{n}</div><h3><a href="{e(t["url"])}">{e(t["title"])}</a></h3>{badges(t.get("badges"))}<p>{t["body"]}</p><div class="tbyline">{refs_html(t.get("refs"))}{" · " + e(t["meta"]) if t.get("meta") else ""}</div></div>')
        body.append("</div>")
    if ed.get("timeline"):   # [{"month": "January", "events": ["<b>Jan 6</b> html ...", ...]}]
        body.append('<h2 class="section" id="timeline">Timeline</h2><div class="timeline">')
        for m in ed["timeline"]:
            body.append(f'<div class="tl-month"><h3>{e(m["month"])}</h3><ul>' + "".join(f"<li>{x}</li>" for x in m["events"]) + "</ul></div>")
        body.append("</div>")
    for s in ed["sections"]: body.append(arch_section(s))
    b = "\n".join(body)
    o.append(b)
    o.append(f'<footer><p>{ed["footer"]}</p>{arch_editions(period, by_date)}{sources(b)}<p><a href="index.html">← {e(plabel)}</a> · <a href="../index.html">Archive</a> · <a href="../../index.html">All dates</a></p></footer></div></body></html>')
    os.makedirs(f"archive/{period}", exist_ok=True)
    open(f"archive/{period}/{kind}.html", "w", encoding="utf-8").write("\n".join(o))

def arch_card(x):
    n, _ = ARCH[x["kind"]]
    return f'<a class="paper" href="{x["kind"]}.html">{img(x.get("og_image"), n, "")}<div class="pk">{e(n)}</div><h3>{e(x["title"])}</h3><p>{e(x["description"])}</p><div class="pm">{count_items(x)} items + Top 10</div></a>'

def arch_landing(period, eds, by_date):
    eds = sorted(eds, key=lambda x: list(ARCH).index(x["kind"]))
    ptype, plabel, prange, _ = period_info(period)
    lead = next((x for x in eds if x.get("og_image")), eds[0])
    tag = "Quarterly" if ptype == "quarter" else "Monthly"
    o = [head(f"Physical AI Archive · {plabel}", f"Physical AI Roundups {tag.lower()} archive for {prange}: " + ", ".join(ARCH[x["kind"]][0] for x in eds) + ".", lead.get("og_image"), f"{SITE}/archive/{period}/", "../../", "website"),
         f'<div class="topbar"><span>{nav_left("../../")}</span><span><a href="../index.html">Archive</a></span></div>']
    o.append(f'<header class="masthead"><div class="kicker"><span class="wkbadge archbadge">{tag} archive</span> {len(eds)} papers</div><h1><a href="index.html">{e(plabel)}</a></h1><div class="dateline">{e(eds[0].get("period_label", prange))}</div></header>')
    note = next((x.get("status_note") for x in eds if x.get("status_note")), "")
    if note: o.append(f'<div class="archnote">{note}</div>')
    o.append('<div class="papers">' + "".join(arch_card(x) for x in eds) + "</div>")
    o.append(arch_editions(period, by_date).replace('href="../../', 'href="../../'))
    o.append('<footer><a href="../index.html">← Archive</a> · <a href="../../index.html">All dates</a></footer></div></body></html>')
    open(f"archive/{period}/index.html", "w", encoding="utf-8").write("\n".join(o))

def arch_index(by_period):
    ps = sorted(by_period, key=lambda p: (p[:4], p[5:] if p[5] != "Q" else f"{3*int(p[6]):02d}z"), reverse=True)
    lead = next((x.get("og_image") for p in ps for x in by_period[p] if x.get("og_image")), None)
    o = [head("Physical AI Roundups · Archive", "Quarterly and monthly Physical AI summaries: research, news and viral & project ideas, every item linked to its source.", lead, f"{SITE}/archive/", "../", "website"), topbar("../")]
    o.append('<header class="masthead"><div class="kicker">Quarterly · Monthly</div><h1><a href="index.html">The Archive</a></h1><div class="dateline">Research, News and Viral &amp; Project Ideas, summarized by quarter and by month</div></header>')
    for label, pred in (("Monthly summaries", lambda p: p[5] != "Q"), ("Quarterly summaries", lambda p: p[5] == "Q")):
        sel = [p for p in ps if pred(p)]
        if not sel: continue
        o.append(f'<h2 class="section">{label}</h2><ul class="editions">')
        for p in sel:
            ptype, plabel, prange, _ = period_info(p)
            eds = sorted(by_period[p], key=lambda x: list(ARCH).index(x["kind"]))
            links = " · ".join(f'<a href="{p}/{x["kind"]}.html">{e(ARCH[x["kind"]][0])}</a>' for x in eds)
            note = next((x.get("status_note") for x in eds if x.get("status_note")), "")
            o.append(f'<li><div class="d">{e(prange)}</div><a class="t" href="{p}/index.html">{e(plabel)}</a><div class="pl">{links}</div>{f"<div class=pm>{note}</div>" if note else ""}</li>')
        o.append("</ul>")
    o.append('<footer><a href="../index.html">← All dates</a></footer></div></body></html>')
    open("archive/index.html", "w", encoding="utf-8").write("\n".join(o))


def fmt_num(n):
    if n is None or n < 0: return "—"
    return f"{n:,}"

def fmt_day(s):
    y, m, d = (int(x) for x in s.split("-"))
    return f"{MONTHS[m-1][:3]} {d}, {y}"

def sort_posts(posts):
    """Views descending; posts with no view count last, then by likes, then date."""
    def key(p):
        v, likes, d = p.get("views"), p.get("likes") or 0, p.get("date") or ""
        if v is None or v < 0: return (1, -likes, d)
        return (0, -v, -likes, d)
    return sorted(posts, key=key)

def render_sim_demos(ed):
    """Standing section: sim-demos/index.html from data/sim-demos.json (kind sim-demos)."""
    url = f"{SITE}/sim-demos/"
    o = [head(ed["title"], ed["description"], ed.get("og_image"), url, "../", "website"), topbar("../")]
    o.append(f'<header class="masthead"><div class="kicker">X posts · Simulation demos</div><h1><a href="index.html">{e(ed["title"])}</a></h1><div class="dateline">{e(ed.get("date_label", ""))}</div></header>')
    if ed.get("intro"): o.append(f'<div class="lede">{e(ed["intro"])}</div>')
    sb = ed.get("start_building") or {}
    if sb:
        o.append('<div class="startbox">')
        if sb.get("heading"): o.append(f'<h2>{e(sb["heading"])}</h2>')
        o.append(sb["html"])
        o.append("</div>")
    if ed.get("standouts"):
        o.append('<h2 class="section" id="standouts">Standouts to copy</h2>')
        o.append('<div class="top3 top10">')
        for n, t in enumerate(ed["standouts"], 1):
            href = e(t.get("url") or f"https://x.com/{t['user']}/status/{t['id']}")
            who = f'<a href="https://x.com/{e(t["user"])}">@{e(t["user"])}</a>'
            o.append(
                f'<div class="t"><div class="n">{n}</div>'
                f'<h3>{who}: {e(t["desc"])}</h3>'
                f'{badges([[fmt_num(t["likes"]) + " likes", t.get("url") or "", "x"], [fmt_num(t["views"]) + " views", t.get("url") or "", "x"]])}'
                f'<p>{e(t.get("why", ""))}</p>'
                f'<div class="tbyline">{e(t["tool"])} · {e(fmt_day(t["date"]))} · <a href="{href}">Open post</a></div></div>'
            )
        o.append("</div>")
    # jump-to TOC, then one table per tool, grouped by category
    toc = ['<nav class="toc simtoc">']
    body = []
    for cat in ed["categories"]:
        toc.append(f'<div class="cat"><b><a href="#{e(cat["id"])}">{e(cat["name"])}</a></b> ')
        toc.append(" ".join(f'<a href="#{e(t["id"])}">{e(t["name"])} ({len(t["posts"])})</a>' for t in cat["tools"]))
        toc.append("</div>")
        body.append(f'<h2 class="section" id="{e(cat["id"])}">{e(cat["name"])}</h2>')
        for t in cat["tools"]:
            posts = sort_posts(t["posts"])
            cap_bits = [f"{len(posts)} post{'s' if len(posts) != 1 else ''}"]
            if t.get("repos"):
                cap_bits.append(" · ".join(f'<a href="{e(r["url"])}">{e(r["label"])}</a>' for r in t["repos"]))
            body.append(f'<h3 class="subhead" id="{e(t["id"])}">{e(t["name"])}<small>{ " · ".join(cap_bits) }</small></h3>')
            body.append('<div class="table-wrap"><table class="ledger posts"><thead><tr>')
            body.append("".join(f'<th{c[1]}>{c[0]}</th>' for c in (
                ("Creator", ""), ("What it shows", ""), ("Robot", ""), ("Date", ""),
                ("Likes", ' class="num"'), ("Views", ' class="num"'), ("Link", ""),
            )))
            body.append("</tr></thead><tbody>")
            for p in posts:
                href = e(p.get("url") or f"https://x.com/{p['user']}/status/{p['id']}")
                views = fmt_num(p.get("views"))
                body.append(
                    "<tr>"
                    f'<td><a href="https://x.com/{e(p["user"])}">@{e(p["user"])}</a></td>'
                    f'<td>{e(p["desc"])}</td>'
                    f'<td>{e(p.get("robot", ""))}</td>'
                    f'<td>{e(fmt_day(p["date"]))}</td>'
                    f'<td class="num">{fmt_num(p.get("likes"))}</td>'
                    f'<td class="num">{views}</td>'
                    f'<td><a href="{href}">Open</a></td>'
                    "</tr>"
                )
            body.append("</tbody></table></div>")
    toc.append("</nav>")
    o.append("".join(toc))
    b = "\n".join(body)
    o.append(b)
    o.append(f'<footer><p>{ed["footer"]}</p>{sources(b + (ed.get("start_building") or {}).get("html", "") + "".join(toc))}<p><a href="../index.html">← All dates</a></p></footer></div></body></html>')
    os.makedirs("sim-demos", exist_ok=True)
    open("sim-demos/index.html", "w", encoding="utf-8").write("\n".join(o))

if __name__ == "__main__":
    eds, sim_demos = [], None
    for pth in sorted(glob.glob("data/*.json")):
        ed = json.load(open(pth, encoding="utf-8"))
        if ed.get("kind") == "sim-demos":   # standing section, not a dated paper
            sim_demos = ed
            continue
        assert ed["kind"] in KINDS, ed["kind"]
        eds.append(ed)
    by_date = {}
    for ed in eds:
        render(ed); by_date.setdefault(ed["date"], []).append(ed)
        if ed["kind"] in ("research", "news") and ed["date"] in LEGACY_DATES: stub(ed)
    for d, x in by_date.items(): landing(d, x)
    redirects(by_date)
    vaults = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob("data/ideas/*.json"))]
    for v in vaults: render_ideas(v)
    archive = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob("data/archive/*.json"))]
    by_period = {}
    for a in archive:
        assert a["kind"] in ARCH and re.fullmatch(r"\d{4}-(Q[1-4]|0[1-9]|1[0-2])", a["period"]), (a["kind"], a["period"])
        render_archive(a, by_date); by_period.setdefault(a["period"], []).append(a)
    for pth, x in by_period.items(): arch_landing(pth, x, by_date)
    if by_period: arch_index(by_period)
    if sim_demos: render_sim_demos(sim_demos)
    home(by_date, vaults, by_period, sim_demos)
    open(".nojekyll", "w").close()
    extra = f", plus sim-demos ({sum(len(t['posts']) for c in sim_demos['categories'] for t in c['tools'])} posts)" if sim_demos else ""
    print("built", len(eds), "papers across", len(by_date), "dates" + extra)
