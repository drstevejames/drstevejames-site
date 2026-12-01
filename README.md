# drstevejames.com

Static site. Plain HTML and one CSS file, served as-is by GitHub Pages. Every page is real
HTML on first load, so it is readable by Google, by scrapers, and by the AI assistants people
ask for recommendations.

Rebuilt 1 December 2026 from `marketing/website-copy.md` (the settled page text), the approved
photographs from the December 2023 Dominic James shoot, and The Health Map v3.

## Structure

```
index.html              Home
approach/               Approach — the energy model, signals, what gets measured
the-baseline/           The Baseline — what it is, the day of testing, the cost
the-programme/          The Programme — The Week, The Review, the cost, The Year
evidence/               Evidence — every test and questionnaire, and what isn't promoted
about/                  About Dr Steve James
book/                   Book an initial talk
for-referrers/          For referrers (linked from the footer and the Book page)
404.html                Not-found page
css/style.css           The whole design system
img/                    Web-sized photographs (800 and 1600 px) and the Health Map
js/captions-off.js      Turns YouTube's own captions off on the clips (they have burned-in subtitles)
robots.txt              Open to all crawlers including AI, deliberately
sitemap.xml             Update when pages are added
_build/                 How the pages were generated — not published (see below)
```

## Editing

Small wording changes: open the page's `index.html` in a text editor and change the text
between the tags.

Larger changes: the pages are generated from the copy file, so the copy stays the single
source of truth. From the Health Awakening project folder:

```
python3 _build/build_site.py marketing/website-copy.md <web-image-folder> _build/site.css <this-repo>
python3 _build/verify.py marketing/website-copy.md <this-repo>
```

`build_site.py` renders the copy verbatim and refuses to write a page if an editorial note
(anything in `**[ ... ]**`) would appear on it. `verify.py` checks every sentence of the copy
is on its page and that no link or image is broken. `export_images.py` makes the web-sized
photographs from the full-resolution originals, with the crops used on the site.

Folders starting with an underscore are not published by GitHub Pages.

Colours, type and spacing are controlled from the `:root` block at the top of the stylesheet.

## Still open

- Two passages are held back in `_build/held.json` pending Steve's decision: the About section
  "The time it cost me something" and the Weller sunlight sentence on Evidence. Empty the
  lists there and rebuild to restore them.
- No privacy page yet — the footer does not link to one.
- No wordmark: the header sets "Dr Steve James · Whole Life Medicine" in type, per BRAND.md.
- Video testimonials are embedded from YouTube (`youtube-nocookie.com`); ids are in
  `marketing/testimonials/video/links.md`.
- The hero has no measurement visual beneath it yet. BRAND.md asks for the VO₂ max curve or a
  photographed page there when one exists.

## Going live on drstevejames.com

1. Merge this branch into `main` and push.
2. Repository **Settings → Pages**: source `main`, folder `/ (root)`.
3. Under **Custom domain**, enter `drstevejames.com`. This writes a `CNAME` file.
4. At the domain registrar, point DNS at GitHub Pages — check the current addresses in
   GitHub's documentation ("Managing a custom domain for your GitHub Pages site") rather than
   copying them from an old note.
5. Tick **Enforce HTTPS** once the certificate has issued.

## Do not commit video or raw photography

See `.gitignore`. Video is hosted on YouTube and embedded; full-resolution photographs stay in
`brand/artwork/photos/`.
