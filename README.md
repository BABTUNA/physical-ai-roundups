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
- Sim Demos: https://babtuna.github.io/physical-ai-roundups/sim-demos/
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
archive/index.html            archive index: quarters and months, newest first (generated)
archive/<YYYY-Qn>/            quarterly archive: index.html + research.html, news.html, viral.html (generated)
archive/<YYYY-MM>/            monthly archive: same three papers for one month (generated)
data/archive/<kind>-<YYYY-Qn|YYYY-MM>.json   source content for each archive paper
data/sim-demos.json           source for the standing Sim Demos section
sim-demos/index.html          Physical AI Sim Demos on X (generated)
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

## Recipe: archive papers (quarterly and monthly)

The archive at `https://babtuna.github.io/physical-ai-roundups/archive/` holds longer papers that summarize a whole quarter (`2026-Q1` … `2026-Q4`) or month (`2027-01`, …). They use the same three kinds and section layouts as the dailies: `research`, `news` and `viral`. The home page links the archive in a banner under the masthead.

**Monthly rule:** on the 1st of each month, from Jan 1, 2027, publish `research`, `news` and `viral` for the month that just ended. Each one covers every edition from that month. On Jan 1, 2027 also finalize `2026-Q4`: extend it to Dec 31, drop `status_note` and "(in progress)", and remove "(so far)" from `top10_heading`. Do the same for each later quarter when it ends.

1. Write `data/archive/<kind>-<period>.json`. `kind` is `research`, `news` or `viral`. `period` is `YYYY-Qn` for a quarter or `YYYY-MM` for a month. Copy the shape of `data/archive/<kind>-2026-Q3.json`.
   - Required keys: `kind`, `period`, `period_label` (for example `"November 1 – 30, 2026"`), `title`, `description` (Slack unfurl text), `og_image` (a public image URL), `lede` (1–2 sentences of HTML), `top10` and `sections`, plus `footer` (a "Compiled <date> ..." line; the builder appends the source list).
   - `top10`: exactly 10 items, each `{title, url, body, refs, badges, meta}` (meta is the date, e.g. `"Nov 12"`). `top10_heading` is `"Top 10 of the month"` for monthly papers and `"Top 10 of the quarter"` for quarterly ones; it renders as a numbered strip.
   - `timeline` (needed for quarters, optional for months): `[{month: "October", events: ["<b>Oct 7</b> <a href=…>Mecka $60M</a>", …]}]`.
   - `status_note` (optional): HTML for a highlighted box under the masthead. Use it for a period that is still in progress.
   - `sections`: each one is `{heading, intro?, notes?, items?, groups?, ledger?}`.
     - `items` uses the same item keys as the dailies (`title, url, img, body, badges, byline, refs, tags, stat`).
     - `groups` is `[{subhead, intro?, items}]`, for month or platform subheads (Viral in Physical AI uses X / YouTube / Hacker News / Reddit).
     - `notes` is a list of one-line HTML strings.
     - `ledger` is `{heading, rows, total}`, with the same row shape as the daily news ledger. Use it once in News → Funding.
   - Section order:
     - **news**: Funding (image cards, then the ledger), Autonomous Vehicles, Robotics Labs, Policy, Defense & Security.
     - **research**: World Models / 3D / SLAM, VLAs & Robot Policies, Sim & Robot Learning / Data, Hardware & Sensors. Research has no hero image; its `lede` is the opening.
     - **viral**: Maker / Arduino / ESP32, Viral in Physical AI (`groups` by platform), Cool Ideas & Concepts for Latent Worlds, Viral in Tech, Videos.
   - Funding total: count only closed rounds with a disclosed USD amount, each with its own primary or press source. Rounds that are RMB-only, "up to", approximate, reported only, in talks, IPOs, or secondary/stock deals get a row with `counted: "No (...)"`. The `total` line says what was left out.
   - Every item needs a direct inline link. Use only real counts, read on the build date. Use public image URLs, check each returns 200, and keep to about 25 per paper. Dates must fall inside the period.
   - Links to every dated edition in the period (`<YYYY-MM-DD>/<kind>.html`) are added automatically from the date folders. The archive index and period landing pages are generated too.
2. Run `python3 tools/build.py`. It writes `archive/<period>/<kind>.html`, `archive/<period>/index.html`, `archive/index.html` and the home banner.
3. `git add -A && git commit -m "Archive <period>" && git push origin main`.
4. Verify that `curl -s -o /dev/null -w "%{http_code}" https://babtuna.github.io/physical-ai-roundups/archive/<period>/<kind>.html` returns `200` for each paper and for `archive/` and `archive/<period>/`.


## Recipe: refresh the Sim Demos section

The standing page at `https://babtuna.github.io/physical-ai-roundups/sim-demos/` is a curated list of real X posts showing Physical AI demos in simulation. It is not a dated edition. The home page links it in a banner under the Archive one, and every page's topbar includes a Sim Demos link next to Archive.

1. Edit `data/sim-demos.json`. Keep `kind` as `sim-demos`. The file holds the intro, the "Where to start building" box (`start_building` HTML, with repo links), the 10 standouts (`why` plus post fields), and `categories` → `tools` → `posts`.
   - Post fields: `id`, `user`, `date` (YYYY-MM-DD), `likes`, `views` (use `-1` if a view count was not returned), `tool`, `robot`, `desc`, `url` (`https://x.com/<user>/status/<id>`).
   - Optional `repos` on a tool: `[{label, url}, ...]`, shown in the table caption with the post count.
   - Use only real posts and real like/view counts, read on the compile date. Update `engagement_note`, `date_label` and `footer` when you refresh counts.
   - `tools/build.py` skips this file in the daily-paper loop (`data/*.json` still loads it, but a `kind` of `sim-demos` is handled separately), so existing paper kinds are unchanged.
2. Run `python3 tools/build.py` from the repo root. It writes `sim-demos/index.html` and updates the home banner and shared topbar. Each tool table is sorted by views (highest first; posts with no view count last, then by likes).
3. `git add -A && git commit -m "Refresh sim-demos" && git push origin main`.
4. Verify: `curl -s -o /dev/null -w "%{http_code}" https://babtuna.github.io/physical-ai-roundups/sim-demos/` returns `200`, and the home page HTML includes `href="sim-demos/index.html"`.

Pages setup (one time): Settings → Pages → Deploy from a branch → `main` / `(root)`.
