# drstevejames.com

Static site. No build step, no framework, no dependencies. Plain HTML and one CSS file,
which is the entire point — every page is real HTML on first load and therefore readable by
Google, by scrapers, and by the AI assistants people increasingly ask for recommendations.
The previous Hostinger site rendered client-side and was effectively invisible to all three.

## Preview it locally

Double-click `index.html`. It opens in your browser and behaves exactly as it will live.

## Structure

```
index.html              Home
programme/              The programme and pricing
testing/                What is measured and why
stress/                 Stress, sleep, circadian rhythm
movement/               Muscle, VO2 max, training protocols, morning sequence
relationships/          Relationship health
assessment/             Health Patterns questionnaire landing page
about/                  About Dr Steve James
404.html                Not-found page
css/style.css           The whole design system
img/                    Optimised web images (photography goes here)
robots.txt              Open to all crawlers including AI, deliberately
sitemap.xml             Update when pages are added
```

## Editing

Copy lives directly in the HTML. To change wording, open the relevant `index.html` in any
text editor and edit the text between the tags. Anything inside `<!-- -->` is a comment and
does not appear on the page.

Colours, type and spacing are all controlled from the `:root` block at the top of
`css/style.css`. Changing a value there changes it everywhere.

## Placeholders still to replace

- `.img-placeholder` blocks — swap for real `<img>` tags once photography exists
- Google Form link on `assessment/index.html` — two `href="#"` to replace
- Logo `<img>` tags in `index.html` and `about/index.html` are commented out pending
  confirmation of permitted use
- Attribution on the home page pull quote

## Deploying to GitHub Pages

1. Create a public repository, e.g. `drstevejames-site`
2. Push this folder to the `main` branch
3. Repository **Settings** → **Pages** → Source: `main`, folder `/ (root)`
4. Under **Custom domain**, enter `drstevejames.com` — this writes a `CNAME` file
5. At the domain registrar, point DNS at GitHub:
   - `A` records on the apex: `185.199.108.153`, `185.199.109.153`,
     `185.199.110.153`, `185.199.111.153`
   - `CNAME` on `www` → `<username>.github.io`
6. Tick **Enforce HTTPS** once the certificate issues, usually within the hour

Verify those A records against GitHub's current documentation at deploy time — they have
changed before.

## Do not commit video

See `.gitignore`. GitHub has a 100MB per-file limit and video will break the repository.
Host video on YouTube and embed it.
