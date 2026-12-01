#!/usr/bin/env python3
"""Build drstevejames.com as plain static HTML from marketing/website-copy.md.

usage: build_site.py <website-copy.md> <img-dir> <site.css> <out-dir>

The page text is rendered from the copy file verbatim. Editorial notes
(anything in **[ ... ]**) never reach the output; the build fails if one does.
"""
import re, sys, shutil, pathlib, html as H
import markdown
from PIL import Image

COPY, IMG, CSS, OUT = (pathlib.Path(a) for a in sys.argv[1:5])
import json
HELD = json.loads((pathlib.Path(__file__).parent / "held.json").read_text(encoding="utf-8"))
SITE = "https://drstevejames.com/"
WA = "https://wa.me/447346004233"
PHONE = "+44 7346 004233"

src = COPY.read_text(encoding="utf-8").split("\n## Before shipping")[0]
parts = re.split(r"^# (?=[A-Z])", src, flags=re.M)
RAW = {}
for pp in parts[2:]:
    t, _, b = pp.partition("\n")
    RAW[t.strip()] = b
for _page, _ins in HELD.get("insert_before", {}).items():
    for _mark, _md in _ins.items():
        assert RAW[_page].count(_mark + "\n") == 1, _mark
        RAW[_page] = RAW[_page].replace(_mark + "\n", _md + _mark + "\n")

NAV = [("approach", "Approach"), ("the-baseline", "The Baseline"), ("the-programme", "The Programme"),
       ("evidence", "Evidence"), ("about", "About")]

VIDEO = {  # marketing/testimonials/video/links.md
    "neale-home": "CY-mRG4m26A", "neale-programme": "saCGUlEAnrw", "neale-about": "nKJHPEl595M",
    "neale-baseline": "YX8Sn79Ldko", "kate-home": "RYhPQN_uEz0", "kate-programme": "2vH7i6wgsqg",
    "kate-about": "XErBaD3cuBI", "kate-approach": "3JM3-zkls74",
}
WHO = {"neale": "Neale, Former UK MD, Fortune Global 500 Company", "kate": "Kate, Senior Partner, Professional Services Firm"}

LABELS = {"Hero", "The physician", "The uncomfortable sentence", "The promise", "Proof",
          "The process", "The step", "Opening"}


# ---------------------------------------------------------------- parsing
def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def clean(md, root):
    for a, z in HELD.get("replace", {}).items():
        md = md.replace(a, z)
    md = re.sub(r"(?<!\[)\+44 7346 004233(?!\]\()", f"[{PHONE}]({WA})", md)
    md = re.sub(r"\*\*\[(?:(?!\*\*\[).)*?\]\*\*", "", md, flags=re.S)
    md = re.sub(r"\[Secondary link:.*?\]", "", md)
    md = "\n\n".join(p for p in re.split(r"\n\s*\n", md) if not p.lstrip().startswith(tuple(HELD["paragraphs"])))
    md = md.replace("*(The eight words on the map, v3, 12 October 2026.)*", "")
    md = md.replace("[evidence page]", f"[evidence page]({root}evidence/)")
    md = md.replace("[For referrers]", f"[For referrers]({root}for-referrers/)")
    # lines opening with an em dash are list items, unless they attribute the quote above them
    out, prev = [], ""
    for line in md.split("\n"):
        if line.startswith("— ") and not prev.rstrip().endswith(('"*', '”*')):
            line = "- " + line[2:]
        if line.strip():
            prev = line
        out.append(line)
    return "\n".join(out)


def parse(body, root):
    secs = [dict(level=0, title=None, blocks=[])]
    bq, para, in_note = [], [], False

    def flush_bq():
        if bq:
            md = clean("\n".join(bq), root).strip()
            if md:
                secs[-1]["blocks"].append(md)
            bq.clear()

    def flush_para():
        if para:
            md = clean("\n".join(para), root).strip()
            if md:
                secs[-1]["blocks"].append(md)
            para.clear()

    for line in body.splitlines():
        if line.startswith(">"):
            flush_para()
            bq.append(line[2:] if line.startswith("> ") else line[1:])
            continue
        flush_bq()
        s = line.strip()
        if in_note:
            if s.endswith("]**"):
                in_note = False
            continue
        if s.startswith("**["):
            flush_para()
            if not s.endswith("]**"):
                in_note = True
            continue
        if s == "---":
            flush_para()
            continue
        m = re.match(r"(#{2,4}) (.*)", line)
        if m:
            flush_para()
            secs.append(dict(level=len(m.group(1)), title=m.group(2).strip(), blocks=[]))
        elif s == "":
            flush_para()
        else:
            para.append(line)
    flush_bq(); flush_para()
    return secs


def md2html(md):
    h = markdown.markdown(md, extensions=["tables", "smarty"])
    # numbered steps: "**1 · Title**" opening a paragraph becomes a step heading
    h = re.sub(r"<p><strong>(\d) · (.*?)\.?</strong>\s*</p>", r'<h3 class="step"><span class="n">0\1</span><span>\2</span></h3>', h, flags=re.S)
    h = re.sub(r"<p><strong>(\d) · (.*?)\.?</strong>\s*\n", r'<h3 class="step"><span class="n">0\1</span><span>\2</span></h3>\n<p>', h, flags=re.S)
    # client quotes: an italic quoted paragraph, optionally attributed after a dash
    def quote(m):
        who = m.group(2).strip()
        who = re.sub(r"^(—|&mdash;|-)\s*", "", who)
        foot = f"<footer>{who}</footer>" if who else ""
        return f'<blockquote class="q"><p>{m.group(1)}</p>{foot}</blockquote>'
    h = re.sub(r"<p><em>(&ldquo;(?:(?!</p>).)*?&rdquo;)</em>((?:(?!</p>).)*?)</p>", quote, h, flags=re.S)
    # tables: the copy uses an empty header row
    h = re.sub(r"<thead>.*?</thead>", "", h, flags=re.S)
    h = h.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return h


def blocks_html(blocks):
    return "\n".join(md2html(b) for b in blocks)


def by_title(secs):
    return {s["title"]: s for s in secs if s["title"]}


# ---------------------------------------------------------------- pieces
DIM = {}
for p in IMG.glob("*"):
    with Image.open(p) as im:
        DIM[p.name] = im.size


def img(name, alt, root, sizes="(min-width: 800px) 720px, 100vw", eager=False, cls=""):
    w, h = DIM[f"{name}-1600.jpg"]
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="{root}img/{name}-800.jpg" srcset="{root}img/{name}-800.jpg 800w, {root}img/{name}-1600.jpg 1600w" '
            f'sizes="{sizes}" width="{w}" height="{h}" alt="{H.escape(alt, quote=True)}" {load}>')


def figure(name, alt, root, cap=None, **kw):
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure class="fig">{img(name, alt, root, **kw)}{c}</figure>'


MAP_ALT = ("The Health Map. The outer ring is the adaptation cycle: resources (food, water, air, light), "
           "challenges (physical, emotional, mental, environmental) and recovery / integration (sleep, rest, play). "
           "Inside it are the signals, the messages your body sends itself: growth, energy, hormones, body clock, "
           "safety, threat, protect and repair. At the centre, five areas make up your health state: physical capacity, "
           "brain capacity, connection, self-trust and meaning.")


def health_map(root):
    w, h = DIM["health-map.png"]
    return (f'<figure class="fig map-fig"><a href="{root}img/health-map.png"><img class="map-img" src="{root}img/health-map.png" width="{w}" height="{h}" '
            f'loading="lazy" decoding="async" alt="{H.escape(MAP_ALT, quote=True)}"></a>'
            f'<figcaption><a href="{root}img/health-map.png">Open the map at full size</a></figcaption></figure>')


def videos(keys):
    out = []
    for k in keys:
        who = WHO[k.split("-")[0]]
        out.append(
            f'<figure class="vid"><div class="frame"><iframe src="https://www.youtube-nocookie.com/embed/{VIDEO[k]}?rel=0&amp;modestbranding=1&amp;cc_load_policy=3&amp;enablejsapi=1" '
            f'title="{who.split(',')[0]}, in their own words" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" '
            f'allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div><figcaption>{who}</figcaption></figure>')
    return f'<div class="videos n{len(keys)}">' + "".join(out) + "</div>"


def cta(md, root, book=True):
    """The closing step: the copy's own words, then the two ways to act on them."""
    lines = [l for l in md.splitlines() if l.strip()]
    text = " ".join(l for l in lines if not l.lower().startswith("whatsapp"))
    body = md2html(text)
    btns = ""
    if book:
        btns += f'<a class="btn" href="{root}book/">Book an initial talk</a>'
    btns += f'<a class="btn{" ghost" if book else ""}" href="{WA}">WhatsApp {PHONE}</a>'
    return (f'<section class="band cta" id="book"><div class="wrap"><div class="prose">{body}</div>'
            f'<div class="actions">{btns}</div></div></section>')


def head(title, desc, path, root, share_desc=None):
    """share_desc: the line shown under the title when the link is pasted into WhatsApp, iMessage, LinkedIn and so on."""
    url = SITE + path
    share_desc = share_desc or desc
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="format-detection" content="telephone=no">
<title>{H.escape(title)}</title>
<meta name="description" content="{H.escape(desc, quote=True)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Dr Steve James · Whole Life Medicine">
<meta property="og:title" content="{H.escape(title, quote=True)}">
<meta property="og:description" content="{H.escape(share_desc, quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="en_GB">
<meta property="og:image" content="{SITE}img/share-preview.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Dr Steve James, seated, mid-conversation.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}img/share-preview.jpg">
<link rel="stylesheet" href="{root}css/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
"""


def header(root, current):
    def link(s, n):
        cur = ' aria-current="page"' if s == current else ""
        return f'<a href="{root}{s}/"{cur}>{n}</a>'
    home = root or "./"
    home_cur = ' aria-current="page"' if current is None and root != "/" else ""
    links = f'<a href="{home}"{home_cur}>Home</a>' + "".join(link(s, n) for s, n in NAV)
    return f"""<header class="site-head">
  <div class="wrap">
    <a class="brand" href="{home}">Dr Steve James <span>· Whole Life Medicine</span></a>
    <nav class="nav" aria-label="Primary">{links}</nav>
    <div class="head-right">
      <a class="btn small" href="{root}book/">Book an initial talk</a>
      <details class="menu"><summary>Menu</summary><nav aria-label="Menu">{links}{link("book", "Book an initial talk")}{link("for-referrers", "For referrers")}</nav></details>
    </div>
  </div>
</header>
"""


def footer(root):
    links = f'<li><a href="{root or "./"}">Home</a></li>' + "".join(f'<li><a href="{root}{s}/">{n}</a></li>' for s, n in NAV)
    return f"""<footer class="site-foot">
  <div class="wrap cols">
    <div>
      <p class="name">Dr Steve James <span>·</span> Whole Life Medicine</p>
      <p>Health Awakening Limited, trading as Dr Steve James.</p>
      <p>NHS Consultant in Intensive Care Medicine, King&rsquo;s College Hospital · Honorary Consultant in Metabolic Health, University College Hospital London · Medical Lead, Psychedelic Service, Levitas Clinic · Performance Medicine, Fortius Clinic.</p>
    </div>
    <ul>{links}</ul>
    <ul>
      <li><a href="{root}book/">Book an initial talk</a></li>
      <li><a href="{root}for-referrers/">For referrers</a></li>
      <li><a href="{WA}">WhatsApp {PHONE}</a></li>
    </ul>
  </div>
</footer>
<script src="{root}js/captions-off.js" defer></script>
</body>
</html>
"""


def write(path, htmltext):
    # the guard: no editorial note may reach a page
    visible = re.sub(r"<[^>]+>", " ", htmltext)
    for bad in ("**[", "]**", "ASSET", "⚠", "[", "DESIGN NOTE", "MDU"):
        if bad in visible:
            i = visible.index(bad)
            raise SystemExit(f"editorial text leaked into {path}: ...{visible[max(0, i - 80):i + 80]!r}")
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(htmltext, encoding="utf-8")
    print("wrote", path, len(htmltext) // 1024, "KB")


# ---------------------------------------------------------------- home
def build_home():
    root = ""
    S = by_title(parse(RAW["HOME"], root))
    hero_md, orient_md = S["Hero"]["blocks"]
    hp = [p.strip() for p in re.split(r"\n\s*\n", hero_md) if p.strip()]
    assert len(hp) == 4 and hp[0].startswith("# "), hp
    inline = lambda t: md2html(t)[3:-4]  # strip the wrapping <p>
    proof = S["Proof"]["blocks"]
    assert len(proof) == 1
    proof_html = md2html(proof[0])
    # split the proof at the second client: Neale's figures and words left, Kate's sentence right
    cut = proof_html.index("<p>And the sentence")
    neale_html, kate_html = proof_html[:cut], proof_html[cut:]
    assert neale_html.count("</p></blockquote>") == 1
    neale_html = neale_html.replace("</p></blockquote>", "</p><footer><strong>Neale</strong>, Former UK MD, Fortune Global 500 Company</footer></blockquote>")
    evidence = blocks_html(S["Evidence, briefly"]["blocks"]).replace(
        "The workings are on the evidence page.", 'The workings are on the <a href="evidence/">evidence page</a>.')
    assert 'href="evidence/"' in evidence

    body = f"""<main id="main">

<section class="hero">
  <div class="wrap">
    <div>
      <h1>{inline(hp[0][2:])}</h1>
      <p>{inline(hp[1])}</p>
      <p>{inline(hp[2])}</p>
      <p class="feel">{inline(hp[3])}</p>
      <div class="actions">
        <a class="btn" href="book/">Book an initial talk</a>
        <a class="btn ghost" href="#in-practice">How this works</a>
      </div>
    </div>
    <div class="hero-photo">{img("steve-in-conversation", "Dr Steve James, seated, mid-conversation and gesturing as he explains something.", root, sizes="(min-width: 860px) 46vw, 100vw", eager=True)}</div>
  </div>
</section>

<div class="orient"><div class="wrap">{md2html(orient_md)}</div></div>

<p class="marker">You need to be seen</p>

<section class="sec" id="is-this-you">
  <div class="wrap narrow">
    <h2>Is this you?</h2>
    <div class="prose">{blocks_html(S["Is this you?"]["blocks"])}</div>
  </div>
</section>

<section class="band">
  <div class="wrap narrow">
    <h2>The system isn&rsquo;t built to see you</h2>
    <div class="prose">{blocks_html(S["The system isn't built to see you"]["blocks"])}</div>
  </div>
</section>

<p class="marker">I see you</p>

<section class="sec">
  <div class="wrap narrow">
    <div class="prose big">{blocks_html(S["— I SEE YOU —"]["blocks"])}</div>
    {videos(["kate-home"])}
  </div>
</section>

<section class="sec tight">
  <div class="wrap narrow">
    <div class="prose lead first-big">{blocks_html(S["The physician"]["blocks"])}</div>
    <div class="prose">{blocks_html(S["The uncomfortable sentence"]["blocks"])}</div>
  </div>
</section>

<section class="sec" id="the-health-map">
  <div class="wrap narrow"><h2>The Health Map</h2></div>
  <div class="wrap map-wide">{health_map(root)}</div>
  <div class="wrap narrow"><div class="prose">{blocks_html(S["The Health Map"]["blocks"])}</div></div>
</section>

<p class="marker">You see yourself</p>

<section class="promise">
  <div class="wrap">{blocks_html(S["The promise"]["blocks"])}</div>
</section>

<section class="sec" id="proof">
  <div class="wrap">
    <div class="proof-grid">
      <div><div class="prose">{neale_html}</div>{videos(["neale-home"])}</div>
      <div class="prose">{kate_html}</div>
    </div>
    <p class="note-small">One client&rsquo;s results. Individual outcomes depend on starting point, adherence and clinical circumstances.</p>
  </div>
</section>

<section class="process">
  <div class="split">
    <div class="media">{img("reviewing-dexa-report", "Two pairs of hands over a printed DEXA bone density report on a wooden table, one holding a pen.", root, sizes="(min-width: 860px) 50vw, 100vw")}</div>
    <div class="words">{blocks_html(S["The process"]["blocks"])}</div>
  </div>
</section>

<section class="sec steps" id="in-practice">
  <div class="wrap narrow">
    <h2>What it looks like in practice</h2>
    <div class="prose">{blocks_html(S["What it looks like in practice"]["blocks"])}</div>
  </div>
</section>

<section class="sec ruled" id="evidence-briefly">
  <div class="wrap narrow">
    <h2>Evidence, briefly</h2>
    <div class="prose">{evidence}</div>
  </div>
</section>

<section class="sec ruled notfor" id="who-this-isnt-for">
  <div class="wrap">
    <h2>Who this isn&rsquo;t for</h2>
    <div class="prose">{blocks_html(S["Who this isn't for"]["blocks"])}</div>
  </div>
</section>

{cta(S["The step"]["blocks"][0], root)}

</main>
"""
    page = (head("Dr Steve James · Whole Life Medicine",
                 "A day of testing in London across everything that bears on your health, a consultation that reads all of it together, and three or six months of work. One doctor throughout.",
                 "", root,
                 share_desc="Energy is the currency of life. I measure where yours is going, so you can choose a different life.")
            + header(root, None) + body + footer(root))
    write("index.html", page)


# ---------------------------------------------------------------- inner pages
def build_page(key, slug_, name, desc, h1=None, photo=None, figs=None, vids=None, toc=False, extra=None, top_vids=None):
    """figs: {section title: html placed under that section's heading}; extra: {section title: html placed after its text}."""
    root = "../"
    figs, extra = figs or {}, extra or {}
    secs = [s for s in parse(RAW[key], root) if s["title"] not in HELD["sections"].get(key, [])]
    pre = secs[0]["blocks"]
    lead, aside = "", ""
    if pre:
        first = pre[0]
        m = re.match(r"## (.*?)\n", first + "\n")
        if m:
            h1 = m.group(1).strip()
            first = first[m.end():].strip()
        lead = md2html(first) if first else ""
        if len(pre) > 1:
            aside = '<div class="aside">' + blocks_html(pre[1:]) + "</div>"
    assert h1, key
    h1_html = md2html(h1)[3:-4]

    out, toc_items, step = [], [], ""
    for s in secs[1:]:
        t, sid = s["title"], slug(s["title"])
        if t == "The step":
            step = cta(s["blocks"][0], root)
            continue
        content = blocks_html(s["blocks"])
        if s["level"] == 4:  # a sub-section: stays inside the section above it
            out.append(f'<div class="wrap narrow sub"><h3 id="{sid}">{H.escape(t)}</h3><div class="prose">{content}</div></div>')
            continue
        if out:
            out.append("</section>")
        heading = "" if t in LABELS else f"<h2>{md2html(t)[3:-4]}</h2>"
        if heading:
            toc_items.append((sid, t))
        cls = "sec" if not out else "sec ruled"
        lead_cls = " lead" if t == "Opening" else ""
        out.append(f'<section class="{cls}" id="{sid}"><div class="wrap narrow">{heading}{figs.get(t, "")}'
                   f'<div class="prose{lead_cls}">{content}</div>{extra.get(t, "")}</div>')
    if out:
        out.append("</section>")

    toc_html = ""
    if toc:
        toc_html = '<div class="wrap narrow"><nav class="toc" aria-label="On this page">' + "".join(
            f'<a href="#{i}">{H.escape(t)}</a>' for i, t in toc_items) + "</nav></div>"

    vid_html = ""
    if vids:
        vid_html = f'<section class="sec ruled" id="in-their-words"><div class="wrap">{videos(vids)}</div></section>'

    if photo:
        head_html = (f'<header class="page-head with-photo"><div class="wrap"><div><p class="eyebrow">{name}</p><h1>{h1_html}</h1>'
                     f'<div class="prose lead">{lead}</div>{aside}</div><div class="media">{photo}</div></div></header>')
    else:
        eyebrow = "" if h1 == name else f'<p class="eyebrow">{name}</p>'
        head_html = (f'<header class="page-head"><div class="wrap narrow">{eyebrow}<h1>{h1_html}</h1>'
                     f'<div class="prose lead">{lead}</div>{aside}</div></header>')

    if top_vids:
        head_html += f'\n<section class="sec tight top-vid"><div class="wrap narrow">{videos(top_vids)}</div></section>'
    body = f'<main id="main">\n{head_html}\n{toc_html}\n' + "\n".join(out) + f"\n{vid_html}\n{step}\n</main>\n"
    page = head(f"{name} · Dr Steve James", desc, f"{slug_}/", root) + header(root, slug_) + body + footer(root)
    write(f"{slug_}/index.html", page)


def build_all():
    r = "../"
    wide = "(min-width: 800px) 720px, 100vw"

    build_page("APPROACH", "approach", "Approach",
               "Energy is the currency of life. Resource, challenge and recovery; the signals your body reads; and the health state they set up.",
               h1="Approach",
               figs={"Opening": figure("steve-explaining", "Dr Steve James in profile, explaining something with both hands open.", r, cls="short")},
               extra={"Opening": videos(["kate-approach"]), "Signals and your health state": health_map(r)})

    two_up = ('<div class="two-up">'
              + figure("blood-draw", "A forearm resting on a phlebotomy chair with a butterfly needle in place while blood is drawn.", r, sizes="(min-width: 800px) 350px, 100vw")
              + figure("vo2-max-mask", "Dr Steve James fitting the face mask used to measure oxygen uptake during a VO2 max test.", r, sizes="(min-width: 800px) 350px, 100vw")
              + '</div><p class="cap">These photographs are of me, having the same tests.</p>')
    build_page("THE BASELINE", "the-baseline", "The Baseline",
               "The Baseline: an extensive history, a day of the best investigations available in London, and an unhurried consultation that reads all of it together. £5,000.",
               figs={"A day of the best investigations available": two_up},
               extra={"The picture you leave with": health_map(r)},
               top_vids=["neale-baseline"])

    build_page("THE PROGRAMME", "the-programme", "The Programme",
               "The Programme: three or six months with one doctor, including The Baseline, six consultations and The Review with repeat testing. £12,000.",
               figs={"The Week": figure("treadmill-stride", "Legs mid-stride on a treadmill, blurred with movement.", r)},
               extra={"Where it gets difficult": videos(["kate-programme"])},
               top_vids=["neale-programme"])

    build_page("ABOUT", "about", "About",
               "NHS Consultant in Intensive Care Medicine at King's College Hospital and Honorary Consultant in Metabolic Health at University College Hospital London.",
               photo=img("steve-portrait", "Dr Steve James, smiling, in a dark overcoat.", r, sizes="(min-width: 860px) 400px, 100vw", eager=True),
               figs={"What it's like to sit with me": figure("steve-listening", "Dr Steve James seated at a low table, hands together, listening.", r)},
               extra={"What it's like to sit with me": videos(["neale-about"])},
               top_vids=["kate-about"])

    build_page("BOOK AN INITIAL TALK", "book", "Book an initial talk",
               "Book an initial talk with Dr Steve James. Free, thirty to forty minutes, and it might end with a no.",
               figs={"What I'll ask": figure("questionnaire-hands", "Hands completing a printed form on a clipboard resting on a knee.", r)},
               extra={"The number": f'<div class="actions"><a class="btn" href="{WA}">Message me on WhatsApp</a></div>'})

    build_page("FOR REFERRERS", "for-referrers", "For referrers",
               "For trainers, coaches, therapists and consultant colleagues: who to send, what happens, and what you get back.",
               figs={"What you get back": figure("steve-questionnaire-window", "Dr Steve James writing on a clipboard beside a window, the city behind him.", r)},
               extra={"Sending someone": f'<div class="actions"><a class="btn" href="{WA}">Message me on WhatsApp</a></div>'})

    build_page("EVIDENCE", "evidence", "Evidence",
               "Every test and questionnaire used, why it earned its place, and what I don't promote.",
               figs={"The investigations": figure("pulse-oximeter", "A hand resting on a knee with a pulse oximeter clipped to one finger.", r)},
               toc=True)


def build_misc():
    root = ""
    page = head("Page not found · Dr Steve James", "That page isn't here.", "404.html", "/")
    nav = header("/", None)
    body = ('<main id="main"><header class="page-head"><div class="wrap narrow"><p class="eyebrow">Page not found</p>'
            '<h1>That page isn&rsquo;t here.</h1><div class="prose lead"><p>The site has been rebuilt, so an old link may have moved. '
            'Start from the <a href="/">home page</a>, or go straight to <a href="/book/">book an initial talk</a>.</p></div></div></header></main>\n')
    write("404.html", page + nav + body + footer("/"))
    urls = [""] + [f"{s}/" for s in ("approach", "the-baseline", "the-programme", "evidence", "about", "book", "for-referrers")]
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{SITE}{u}</loc><changefreq>monthly</changefreq></url>\n" for u in urls) + "</urlset>\n")
    (OUT / "sitemap.xml").write_text(sm, encoding="utf-8")
    (OUT / "css").mkdir(exist_ok=True)
    shutil.copy(CSS, OUT / "css" / "style.css")
    (OUT / "js").mkdir(exist_ok=True)
    shutil.copy(CSS.parent / "js" / "captions-off.js", OUT / "js" / "captions-off.js")
    (OUT / "img").mkdir(exist_ok=True)
    for p in IMG.glob("*"):
        if p.name != "health-map-1000.png":
            shutil.copy(p, OUT / "img" / p.name)


build_home()
build_all()
build_misc()
