# Physical AI Roundups

Daily **Research Daily** (papers and launches by field) and **News Daily** (funding, deployments, community, video) editions for Latent Worlds DevRel, published as a static GitHub Pages site.

- Site: https://babtuna.github.io/physical-ai-roundups/
- Edition URL pattern: `https://babtuna.github.io/physical-ai-roundups/<kind>/<YYYY-MM-DD>.html` where `<kind>` is `research` or `news`.

## Layout

```
index.html                 editions list, newest first (generated)
assets/style.css           shared newspaper CSS
research/YYYY-MM-DD.html   one self-contained page per Research Daily (generated)
news/YYYY-MM-DD.html       one self-contained page per News Daily (generated)
data/<kind>-YYYY-MM-DD.json  source content for each edition
tools/build.py             renders data/*.json -> HTML and rebuilds index.html (stdlib only)
.nojekyll                  tells Pages to serve files as-is
```

## Recipe: publish a new edition (for the daily routines)

1. Write the edition as `data/<kind>-<YYYY-MM-DD>.json`. Copy the shape of `data/research-2026-12-02.json` or `data/news-2026-12-02.json`.
   Required keys: `kind`, `date`, `date_label`, `title`, `description` (used for the Slack unfurl), `og_image` (a public image URL), `lede`, `top3` (3 items with `title`, `url`, `body`, `refs`), `sections` (each with `heading` and `items`), `footer`.
   Optional keys: `hero`, `metrics`, `brief`, `lead_story`, and `ledger` for the funding table (news).
   Item keys: `title`, `url`, `img`, `img_alt`, `caption`, `body` (HTML with inline `<a href>` links), `stat`, `byline`, `refs` (a list of `[label, url]`), `tags`.
   Use public image URLs only (no `asset:` URLs). Check each one returns 200 first.
2. Run `python3 tools/build.py` from the repo root. It writes `<kind>/<date>.html` and rebuilds `index.html`, newest first.
3. Commit and push to `main`:
   `git add -A && git commit -m "Add <kind> <date>" && git push origin main`
   (or `gh repo clone`, edit, push). GitHub Pages rebuilds in about 1 minute.
4. Verify: `curl -s -o /dev/null -w "%{http_code}" https://babtuna.github.io/physical-ai-roundups/<kind>/<date>.html` returns `200`.
5. Share that URL in the Slack message. The page carries Open Graph tags (title, description, image), so Slack unfurls it.

Pages setup (one time): Settings → Pages → Build and deployment → Deploy from a branch → `main` / `(root)`.
