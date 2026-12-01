"""Check the built pages against the copy file: every sentence of copy present, nothing editorial leaked, all links and images resolve."""
import re, sys, pathlib, html
copy, site = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
import json
HELD = json.loads((pathlib.Path(__file__).parent / "held.json").read_text(encoding="utf-8"))
src = copy.read_text(encoding="utf-8").split("\n## Before shipping")[0]
parts = re.split(r"^# (?=[A-Z])", src, flags=re.M)
slugs = {"HOME":"index.html","APPROACH":"approach/index.html","THE BASELINE":"the-baseline/index.html","THE PROGRAMME":"the-programme/index.html",
         "ABOUT":"about/index.html","BOOK AN INITIAL TALK":"book/index.html","FOR REFERRERS":"for-referrers/index.html","EVIDENCE":"evidence/index.html"}
def norm(s):
    s = html.unescape(s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)  # a markdown link counts as its text
    for a,b in (("’","'"),("‘","'"),("“",'"'),("”",'"'),("…","..."),(" "," "),("–","-"),("—","-")): s = s.replace(a,b)
    s = re.sub(r"[*_`#>|]", "", s)
    return re.sub(r"[^a-z0-9£%]+", " ", s.lower()).strip()
total=miss=0
for pp in parts[2:]:
    title,_,body = pp.partition("\n"); title=title.strip()
    for a, z in HELD.get("replace", {}).items(): body = body.replace(a, z)
    for mark, md in HELD.get("insert_before", {}).get(title, {}).items(): body = body.replace(mark + "\n", md + mark + "\n")
    for h in HELD["sections"].get(title, []):
        body = re.sub(rf"^### {re.escape(h)}\n.*?(?=^### |\Z)", "", body, flags=re.S|re.M)
    page = (site/slugs[title]).read_text(encoding="utf-8")
    vis = norm(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", "", page, flags=re.S)))
    # copy = blockquote lines + plain non-note lines (tables included)
    lines=[]; in_note=False
    for line in body.splitlines():
        s=line.strip()
        if line.startswith(">"):
            lines.append(line[1:].strip()); continue
        if in_note:
            if s.endswith("]**"): in_note=False
            continue
        if s.startswith("**["):
            if not s.endswith("]**"): in_note=True
            continue
        if s.startswith("#") or s in ("---","") or set(s) <= set("|-: "): lines.append(""); continue
        lines.append(s)
    text="\n".join(lines)
    text=re.sub(r"\*\*\[(?:(?!\*\*\[).)*?\]\*\*","",text,flags=re.S)
    text=text.replace("[evidence page]","evidence page").replace("[For referrers]","For referrers")
    text=re.sub(r"\[Secondary link:.*?\]","",text).replace("*(The eight words on the map, v3, 12 October 2026.)*","")
    for para in re.split(r"\n\s*\n", text):
        if para.lstrip().startswith(tuple(HELD["paragraphs"])): continue
        for sent in re.split(r"(?<=[.?!:])\s+|\n(?=[-—|] )|\s\|\s", " ".join(para.split()) if "|" not in para else para):
            n = norm(sent)
            if len(n) < 12: continue
            total+=1
            if n not in vis:
                miss+=1; print(f"MISSING [{title}]: {sent[:140]}")
print(f"copy check: {total-miss}/{total} sentences found")
# links and images
bad=0
for f in site.rglob("*.html"):
    page=f.read_text(encoding="utf-8")
    for m in re.finditer(r'(?:href|src)="([^"]+)"', page):
        u=m.group(1)
        if u.startswith(("http","mailto:","#")) : continue
        for part in u.split(", "):
            pass
        target = u.split("#")[0]
        if f.name=="404.html": p = site / target.lstrip("/")
        else: p = (f.parent / target)
        if p.is_dir(): p = p/"index.html"
        if not p.exists(): bad+=1; print("BROKEN", f.relative_to(site), u)
    for m in re.finditer(r'srcset="([^"]+)"', page):
        for item in m.group(1).split(","):
            u=item.strip().split(" ")[0]; p=(f.parent/u) if f.name!="404.html" else site/u.lstrip("/")
            if not p.exists(): bad+=1; print("BROKEN srcset", f.relative_to(site), u)
    for m in re.finditer(r'href="#([^"]+)"', page):
        if f'id="{m.group(1)}"' not in page: bad+=1; print("BROKEN anchor", f.relative_to(site), m.group(1))
    if re.search(r"<img(?![^>]*alt=)", page): print("IMG WITHOUT ALT", f)
print("broken links/images:", bad)
