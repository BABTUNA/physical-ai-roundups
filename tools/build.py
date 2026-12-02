#!/usr/bin/env python3
"""Render data/<kind>-<YYYY-MM-DD>.json -> <kind>/<YYYY-MM-DD>.html and rebuild index.html.
Usage: python3 tools/build.py   (run from repo root). Stdlib only."""
import json, glob, os, re, html, sys
SITE = os.environ.get("SITE_URL", "https://babtuna.github.io/physical-ai-roundups").rstrip("/")
KINDS = {"research": ("Research Daily", "Papers & launches by field"), "news": ("News Daily", "Funding, deployments, community & video")}
e = lambda s: html.escape(s or "", quote=True)
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def head(title, desc, og_image, url, css):
    img = f'<meta property="og:image" content="{e(og_image)}"><meta name="twitter:image" content="{e(og_image)}">' if og_image else ""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Physical AI Roundups">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
{img}<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}">
<link rel="stylesheet" href="{css}"></head><body><div class="wrap">'''

def masthead(kind, ed, root):
    name = KINDS[kind][0]
    return f'''<div class="topbar"><span><a href="{root}index.html">Physical AI Roundups</a></span><span>Latent Worlds DevRel</span></div>
<header class="masthead"><div class="kicker">{e(KINDS[kind][1])}</div>
<h1><a href="{root}index.html">Physical AI {e(name)}</a></h1><div class="dateline">{e(ed["date_label"])}</div></header>'''

def img(src, alt, cap, cls=""):
    if not src: return ""
    c = f"<figcaption>{e(cap)}</figcaption>" if cap else ""
    return f'<figure class="{cls}" style="margin:0"><img src="{e(src)}" alt="{e(alt)}" loading="lazy" referrerpolicy="no-referrer" onerror="this.closest(\'figure\').style.display=\'none\'">{c}</figure>'

def card(it):
    t = f'<a href="{e(it["url"])}">{e(it["title"])}</a>' if it.get("url") else e(it["title"])
    refs = " · ".join(f'<a href="{e(u)}">{e(l)}</a>' for l, u in it.get("refs", []))
    tags = "".join(f'<span class="tag">{e(x)}</span>' for x in it.get("tags", []))
    return f'''<article class="card">{img(it.get("img"), it.get("img_alt"), it.get("caption"))}
<h3>{t}</h3><p>{it["body"]}</p><div class="stat">▲ {e(it["stat"])}</div>
<div class="byline">{e(it.get("byline",""))}</div>{f'<div class="refs">{refs}</div>' if refs else ""}<div class="tags">{tags}</div></article>'''

def render(ed):
    kind, date = ed["kind"], ed["date"]
    url = f"{SITE}/{kind}/{date}.html"
    o = [head(ed["title"], ed["description"], ed.get("og_image"), url, "../assets/style.css"), masthead(kind, ed, "../")]
    toc = [("Top 3", "top3")]
    if ed.get("brief"): toc.append(("Brief", "brief"))
    if ed.get("ledger"): toc.append(("Funding ledger", "ledger"))
    toc += [(s["heading"], slug(s["heading"])) for s in ed["sections"]]
    o.append('<nav class="toc">' + "".join(f'<a href="#{i}">{e(t)}</a>' for t, i in toc) + "</nav>")
    o.append(f'<div class="lede">{ed["lede"]}</div>')
    if ed.get("hero"):
        h = ed["hero"]; o.append(img(h["img"], h["alt"], h["caption"], "hero"))
    if ed.get("metrics"):
        o.append('<div class="metrics">' + "".join(f'<div class="metric"><b>{e(m["v"])}</b><span>{e(m["l"])}</span><span style="text-transform:none;letter-spacing:0">{e(m.get("d",""))}</span></div>' for m in ed["metrics"]) + "</div>")
    o.append('<h2 class="section" id="top3">Top 3 today</h2><div class="top3">')
    for n, t in enumerate(ed["top3"], 1):
        refs = " · ".join(f'<a href="{e(u)}">{e(l)}</a>' for l, u in t["refs"])
        o.append(f'<div class="t"><div class="n">{n}</div><h3><a href="{e(t["url"])}">{e(t["title"])}</a></h3><p>{e(t["body"])}</p><div class="byline" style="font:12.5px -apple-system,Segoe UI,Arial,sans-serif;color:#6a6254">{refs} · {e(t.get("meta",""))}</div></div>')
    o.append("</div>")
    if ed.get("brief"):
        o.append('<h2 class="section" id="brief">Four things to know</h2><ul>' + "".join(f"<li>{b}</li>" for b in ed["brief"]) + "</ul>")
    if ed.get("lead_story"):
        l = ed["lead_story"]
        tags = "".join(f'<span class="tag">{e(x)}</span>' for x in l.get("tags", []))
        o.append(f'<h2 class="section">{e(l["heading"])}</h2><div class="cols">{img(l["img"], l["alt"], l["caption"])}<div><div class="byline" style="font:12px -apple-system,Segoe UI,Arial,sans-serif;text-transform:uppercase;letter-spacing:.08em;color:#a3281d">{e(l["kicker"])}</div><p>{l["body"]}</p><div class="stat" style="font:600 13px -apple-system,Segoe UI,Arial,sans-serif;color:#a3281d">▲ {e(l["stat"])}</div><div class="tags">{tags}</div></div></div>')
    if ed.get("ledger"):
        L = ed["ledger"]
        o.append(f'<h2 class="section" id="ledger">{e(L["heading"])}</h2><div class="note">{e(L["note"])}</div><div class="table-wrap"><table class="ledger"><thead><tr>' + "".join(f"<th>{c}</th>" for c in ["Company", "Amount", "Round", "Investors", "Date", "Source"]) + "</tr></thead><tbody>")
        for co, cu, amt, rnd, inv, d, sl, su in L["rows"]:
            o.append(f'<tr><td><a href="{e(cu)}">{e(co)}</a></td><td>{e(amt)}</td><td>{e(rnd)}</td><td>{e(inv)}</td><td>{e(d)}</td><td><a href="{e(su)}">{e(sl)}</a></td></tr>')
        o.append("</tbody></table></div>")
    for s in ed["sections"]:
        o.append(f'<h2 class="section" id="{slug(s["heading"])}">{e(s["heading"])}<small>{len(s["items"])} items</small></h2><div class="grid">' + "".join(card(i) for i in s["items"]) + "</div>")
    o.append(f'<footer>{ed["footer"]}<br><a href="../index.html">← All editions</a></footer></div></body></html>')
    os.makedirs(kind, exist_ok=True)
    open(f"{kind}/{date}.html", "w", encoding="utf-8").write("\n".join(o))

def index(eds):
    eds = sorted(eds, key=lambda x: (x["date"], x["kind"]), reverse=True)
    latest = eds[0]
    desc = "Daily Physical AI research and news roundups for Latent Worlds DevRel. Newest: " + latest["title"]
    o = [head("Physical AI Roundups", desc, latest.get("og_image"), SITE + "/", "assets/style.css").replace('og:type" content="article"', 'og:type" content="website"')]
    o.append('<div class="topbar"><span>Latent Worlds DevRel</span><span>Updated daily</span></div><header class="masthead"><div class="kicker">Papers · Launches · News · Funding</div><h1><a href="index.html">Physical AI Roundups</a></h1><div class="dateline">Research Daily and News Daily, newest first</div></header><ul class="editions">')
    for x in eds:
        d = x["date"]; k = KINDS[x["kind"]][0]
        o.append(f'<li><div class="d">{e(x["date_label"])} · {e(k)}</div><a class="t" href="{x["kind"]}/{d}.html">{e(x["title"])}</a><div>{e(x["description"])}</div></li>')
    o.append("</ul><footer>Static site on GitHub Pages. Every reference in each edition links to its source.</footer></div></body></html>")
    open("index.html", "w", encoding="utf-8").write("\n".join(o))

eds = [json.load(open(p, encoding="utf-8")) for p in glob.glob("data/*.json")]
for ed in eds: render(ed)
index(eds)
open(".nojekyll", "w").close()
print("built", len(eds), "editions")
