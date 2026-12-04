# Physical AI Roundups

Physical AI papers for Latent Worlds DevRel, published as a static GitHub Pages site. Editions come out **Monday, Wednesday and Friday** (a Monday edition covers Fri–Mon, so the weekend is included). Each date is a folder holding up to six papers:

| kind | paper | when |
|---|---|---|
| `research` | Research Daily: papers and technical launches by field, with metric badges | Mon/Wed/Fri |
| `news` | News Daily: Top 3, Funding (cards + ledger), Autonomous Vehicles, Robotics Labs, Policy/Defense & Security | Mon/Wed/Fri |
| `viral` | Viral & Project Ideas: Maker/Arduino/ESP32, Viral in Physical AI (by platform), Cool Ideas & Concepts, Viral in Tech, Videos | Mon/Wed/Fri |
| `research-recap` | Research Weekly Recap | Fridays |
| `chronicle` | Weekly Chronicle (AI Chronicle) | Fridays |
| `viral-recap` | Viral & Project Ideas Weekly Recap: Top 5 viral, best maker builds, best ideas, viral in tech, top videos | Fridays |

- Site: https://babtuna.github.io/physical-ai-roundups/
- Date landing page: `https://babtuna.github.io/physical-ai-roundups/<YYYY-MM-DD>/`
- Paper URL: `https://babtuna.github.io/physical-ai-roundups/<YYYY-MM-DD>/<kind>.html`
- On Fridays the landing page shows the daily papers first, then a dashed "Weekly recaps" tear-off divider, then the weekly recap cards with a Weekly badge (done in `build.py`, so every Friday gets it).
- Old URLs `research/2026-12-0{2,3}.html` and `news/2026-12-0{2,3}.html` are redirect stubs to the new paths. The retired Thursday Dec 3 edition (`2026-12-03/` and its legacy URLs) redirects to `/2026-12-04/` via `REDIRECT_DATES` in `tools/build.py`.

## Layout

```
index.html                    dates, newest first (generated)
<YYYY-MM-DD>/index.html       date landing page: one card per paper that exists (generated)
<YYYY-MM-DD>/<kind>.html      one page per paper (generated)
research/, news/              legacy redirect stubs (generated)
assets/style.css              shared newspaper CSS (white background)
data/<kind>-YYYY-MM-DD.json   source content for each paper
tools/build.py                renders data/*.json -> HTML (stdlib only)
.nojekyll                     tells Pages to serve files as-is
```

## Recipe: publish a paper (for the routines)

1. Write `data/<kind>-<YYYY-MM-DD>.json`. Copy the shape of the latest file of the same kind (for example `data/research-2026-12-02.json`, `data/news-2026-12-02.json`, `data/viral-2026-12-02.json`, or `data/viral-recap-2026-12-04.json` for a weekly recap).
   - Required keys: `kind`, `date`, `date_label`, `title`, `description` (Slack unfurl text), `og_image` (public image URL), `sections` (each with `heading` and `items`), `footer` (a short "Compiled <date> ..." line; the builder appends a linked list of every source used automatically).
   - Optional: `top3` (3 items: `title`, `url`, `body`, `refs`, `badges`, `meta`), `top3_heading`, `lede` (research only, 1–2 sentences), section `intro` (one line), and section `ledger` (news Funding).
   - Item keys: `title`, `url`, `img`, `img_alt`, `caption`, `body` (HTML with inline `<a href>` links), `badges`, `stat`, `byline`, `refs` (`[label, url]` list), `tags`.
   - `badges` are the big metric chips shown under the title: `[label, url, kind]`, kind = `hf` (HF upvotes), `gh` (GitHub stars), `x` (X likes/views), `hn` (HN points), `rd` (Reddit), `yt` (YouTube views), `li` (LinkedIn), `code` (code/weights released), `cite` (citations), `read` (a "read <time> ET" note, no url). Only real counts, never estimates.
   - News funding: put image cards first in the Funding section's `items`, then `ledger` = `{heading, rows, total}`, where each row is `{company, company_url, location, location_url, what, amount, stage, status, counted, investors, source, source_url}` and `total` is the plain day-total line shown as the table footer.
   - Use public image URLs only, check each returns 200, max 20 per paper. Images render with `referrerpolicy="no-referrer"`.
   - Fridays also publish `research-recap`, `chronicle` and `viral-recap` for that date (all three link the week's Mon/Wed/Fri editions in their `lede`). Daily items must stay inside the edition's date window; weekly recaps cover Fri–Fri.
2. Run `python3 tools/build.py` from the repo root. It writes `<date>/<kind>.html`, the `<date>/index.html` landing page and `index.html`.
3. `git add -A && git commit -m "Add <kind> <date>" && git push origin main`. Pages rebuilds in about 1 minute.
4. Verify: `curl -s -o /dev/null -w "%{http_code}" https://babtuna.github.io/physical-ai-roundups/<date>/<kind>.html` returns `200`.
5. Share that URL in Slack (plain text, bare URL). Every page carries Open Graph tags, so Slack unfurls it.

Pages setup (one time): Settings → Pages → Deploy from a branch → `main` / `(root)`.
