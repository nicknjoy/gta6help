#!/usr/bin/env python3
"""Builds one static HTML page per story mission (missions/<slug>.html) from
assets/missions-data.js, plus the static mission index in missions.html and the
mission URLs in sitemap.xml. Run after every change to missions-data.js:
    python3 tools/build_missions.py
"""
import json, os, re, subprocess, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
data = json.loads(subprocess.check_output(["node", "-e",
    "global.window={};require('./assets/missions-data.js');console.log(JSON.stringify({c:window.CHAPTERS,m:window.MISSABLES||[]}))"]))
CH = data["c"]
WHO = {"J": "Jason", "L": "Lucia", "JL": "Jason & Lucia", "": "to be confirmed"}
TODAY = datetime.date.today().isoformat()
BASE = "https://gta6help.in"
CH_BLURB = {
    1: "Chapter 1 follows Jason in the Leonida Keys, running jobs for Brian, Cal and Donnie before he reunites with Lucia.",
    2: "Chapter 2 picks up after Lucia's release, with the pair laying low in Kelly County and scraping together money for a move to Vice City.",
    3: "Chapter 3 brings Jason and Lucia to Vice City, where they work for Boobie and Dre'Quan and get pulled into Raul's bank plans.",
    4: "Chapter 4 is built around the VCIA Takedown, with heist setups for Raul and Kordell's crew alongside the Real Dimez storyline.",
    5: "Chapter 5 is the final stretch of the story. Expect long missions and big set pieces.",
}

def esc(s): return html.escape(str(s), quote=True)
def slug(m):
    if m.get("spoiler"): return "mission-%d" % m["n"]
    s = m["name"].lower().replace("&", "and")
    s = re.sub(r"['’!?.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def words(m): return len((m.get("tips") or "").split()) + 5 * len(m.get("steps") or [])

flat = [(c, m) for c in CH for m in c["missions"]]
os.makedirs("missions", exist_ok=True)
OLD = {}
for f in os.listdir("missions"):
    if f.endswith(".html"):
        OLD[f] = open(os.path.join("missions", f)).read(); os.remove(os.path.join("missions", f))
OLDMOD = dict(re.findall(r"<loc>https://gta6help.in/missions/([^<]+)</loc><lastmod>([^<]+)</lastmod>", open("sitemap.xml").read()))
LASTMOD = {}

HEAD = open("missions.html").read()
analytics = re.search(r'(<script async src="https://pagead2[\s\S]*?insights/script.js"></script>)', HEAD).group(1)

indexable = []
for i, (c, m) in enumerate(flat):
    n, sp = m["n"], bool(m.get("spoiler"))
    name = "Mission %d" % n if sp else m["name"]
    url = "%s/missions/%s.html" % (BASE, slug(m))
    who = WHO.get(m.get("who", ""), "to be confirmed")
    thin = words(m) < 30
    if not thin: indexable.append(url)
    title = "GTA 6 %s Walkthrough%s | GTA6Help.in" % (name, "" if sp else " — Mission %d" % n)
    if sp: title = "GTA 6 Mission %d Walkthrough (Spoiler Warning) | GTA6Help.in" % n
    first = re.split(r"(?<=[.!?])\s", m.get("tips") or "")[0]
    desc = ("How to complete %s in GTA 6 (mission %d, Chapter %d). Play as %s. %s" % (name, n, c["id"], who, "" if sp else first))[:158].rstrip()
    prev = flat[i - 1] if i > 0 else None
    nxt = flat[i + 1] if i + 1 < len(flat) else None
    def link(cm):
        cc, mm = cm
        label = "Mission %d" % mm["n"] + ("" if mm.get("spoiler") else ": " + mm["name"])
        return '<a href="/missions/%s.html">%s</a>' % (slug(mm), esc(label))
    steps = m.get("steps") or []
    body = ""
    if steps:
        body += '<h2>Objectives</h2><ol class="steps">' + "".join("<li>%s</li>" % esc(s) for s in steps) + "</ol>"
    if m.get("tips"):
        body += "<h2>Walkthrough and tips</h2><p>%s</p>" % esc(m["tips"])
    else:
        body += '<h2>Walkthrough and tips</h2><p class="muted">We\'re still putting the full guide together for this mission. The video walkthrough link below covers it in the meantime.</p>'
    if sp:
        body = '<div class="note warn"><b>Spoiler warning.</b> This is a major story mission. The guide below names characters and events from late in the story.</div><details class="spoiler-box"><summary>Show the guide</summary>' + body + "</details>"
    tips = []
    if m.get("heist"): tips.append("This is a heist mission. Stock up on ammo and armour and make a manual save first.")
    if m.get("who") in ("J", "L"): tips.append("It's a %s-only mission, so switch to %s to see the marker." % (who, who))
    if m.get("who") == "JL": tips.append("You control both Jason and Lucia. The game switches between them, and sometimes lets you choose.")
    tips.append("GTA 6 has no mission replay, so keep a manual save from just before this mission if you want to play it again.")
    others = [cm for cm in flat if cm[0]["id"] == c["id"] and cm[1]["n"] != n]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Missions", "item": BASE + "/missions.html"},
            {"@type": "ListItem", "position": 3, "name": name, "item": url}]},
        {"@type": "Article", "headline": "GTA 6 %s walkthrough" % name,
         "author": {"@type": "Organization", "name": "GTA6Help.in"}, "publisher": {"@type": "Organization", "name": "GTA6Help.in"},
         "mainEntityOfPage": url, "image": BASE + "/images/og-image.jpg"}]}
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{'<meta name="robots" content="noindex,follow">' if thin else ''}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
<link rel="canonical" href="{url}">
<link rel="icon" href="/images/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#0d0a14">
<meta property="og:type" content="article">
<meta property="og:site_name" content="GTA6Help.in">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/images/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld)}</script>
{analytics}
</head>
<body data-page="missions">

<div class="page-head">
  <div class="wrap">
    <div class="crumb"><a href="/index.html">Home</a> / <a href="/missions.html">Missions</a> / <a href="/missions.html#chapter-{c['id']}">Chapter {c['id']}</a> / {esc(name)}</div>
    <h1>{esc(name)}</h1>
    <p class="muted">GTA 6 story mission {n} of 91 · Chapter {c['id']}: {esc(c['name'])} · Play as: {esc(who)}{' · Heist' if m.get('heist') else ''}</p>
  </div>
</div>

<div class="wrap mission-page">
  <div class="mp-grid">
    <div><div class="media" id="mp-media" data-n="{n}"></div>
      <label class="mp-done"><input type="checkbox" id="mp-done"> Mark this mission as done (saved in your browser)</label></div>
    <div class="card"><h3>Quick facts</h3><table class="facts">
      <tr><th>Mission</th><td>{n} of 91</td></tr>
      <tr><th>Chapter</th><td>{c['id']}: {esc(c['name'])}</td></tr>
      <tr><th>Character</th><td>{esc(who)}</td></tr>
      <tr><th>Type</th><td>{'Heist' if m.get('heist') else 'Story mission'}</td></tr>
      <tr><th>Previous</th><td>{link(prev) if prev else '—'}</td></tr>
      <tr><th>Next</th><td>{link(nxt) if nxt else 'End of the story'}</td></tr>
    </table></div>
  </div>

  <article class="block">
    {body}
    <h2>Before you start</h2>
    <ul>{''.join('<li>%s</li>' % esc(t) for t in tips)}</ul>
    <p><a class="btn yt" target="_blank" rel="noopener" href="https://www.youtube.com/results?search_query={esc(('GTA 6 ' + (name if not sp else 'mission %d' % n) + ' mission walkthrough').replace(' ', '+'))}">▶ Find more video walkthroughs on YouTube</a></p>
  </article>

  <section class="block" style="padding-top:0">
    <h2>About Chapter {c['id']}: {esc(c['name'])}</h2>
    <p>{esc(CH_BLURB.get(c['id'], ''))} This chapter has {len(c['missions'])} story missions.</p>
    <div class="mp-nav">{'<span>← ' + link(prev) + '</span>' if prev else '<span></span>'}{'<span>' + link(nxt) + ' →</span>' if nxt else ''}</div>
    <details class="more"><summary>All Chapter {c['id']} missions</summary><ul class="cols2">{''.join('<li>' + link(cm) + '</li>' for cm in others)}</ul></details>
    <p><a href="/missions.html">← Back to the full mission list and progress tracker</a></p>
  </section>
</div>

<script src="/assets/missions-data.js"></script>
<script src="/assets/site.js"></script>
</body>
</html>
"""
    page = re.sub(r"\n\n+(?=<link)", "\n", page)
    fn = "%s.html" % slug(m)
    LASTMOD[url] = OLDMOD.get(fn, TODAY) if OLD.get(fn) == page else TODAY
    open("missions/" + fn, "w").write(page)

# static index inside missions.html (readable without JavaScript)
idx = '<!-- MISSION-INDEX:START -->\n<section class="block" id="all-guides"><h2>All mission guides</h2><p class="muted">Every story mission has its own page with objectives, tips and a video walkthrough.</p>'
for c in CH:
    idx += '<h3>Chapter %d: %s</h3><ul class="cols2">' % (c["id"], esc(c["name"]))
    for m in c["missions"]:
        label = "Mission %d" % m["n"] + ("" if m.get("spoiler") else ": " + m["name"])
        idx += '<li><a href="/missions/%s.html">%s</a></li>' % (slug(m), esc(label))
    idx += "</ul>"
idx += "</section>\n<!-- MISSION-INDEX:END -->"
mh = open("missions.html").read()
if "<!-- MISSION-INDEX:START -->" in mh:
    mh = re.sub(r"<!-- MISSION-INDEX:START -->[\s\S]*?<!-- MISSION-INDEX:END -->", lambda _: idx, mh)
else:
    mh = mh.replace('  <section class="block" id="missable">', idx + '\n\n  <section class="block" id="missable">')
open("missions.html", "w").write(mh)

# sitemap
sm = open("sitemap.xml").read()
sm = re.sub(r"\s*<url><loc>https://gta6help.in/missions/[^<]*</loc>.*?</url>", "", sm, flags=re.S)
add = "".join("\n  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (u, LASTMOD[u]) for u in indexable)
sm = sm.replace("</urlset>", add + "\n</urlset>")
open("sitemap.xml", "w").write(sm)
print("pages:", len(flat), "indexable:", len(indexable), "noindex (thin, filled in later):", len(flat) - len(indexable))
