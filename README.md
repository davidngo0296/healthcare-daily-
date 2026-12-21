# US Healthcare & Cash-Pay Pharmacy: Daily Top 10 X Posts

Static archive of the daily top 10 posts on X about US cash-pay pharmacy, telehealth, Rx pricing and PBMs, employer benefits, GLP-1s, regulation, and AI distribution.

The site is plain HTML, Markdown, and JSON. A browser can use the calendar. A script or other reader can fetch the files below, or read `index.html`, and get every post without running JavaScript or signing in.

## Live URLs

GitHub Pages serves this repository from the `main` branch at the root (`/`).

- Site: https://davidngo0296.github.io/healthcare-daily-/
- JSON: https://davidngo0296.github.io/healthcare-daily-/data.json
- Markdown feed: https://davidngo0296.github.io/healthcare-daily-/feed.md
- One day: https://davidngo0296.github.io/healthcare-daily-/days/2026-12-21.html and https://davidngo0296.github.io/healthcare-daily-/days/2026-12-21.md

Replace `2026-12-21` with any archived date (`YYYY-MM-DD`) for that day’s HTML or Markdown page:

- https://davidngo0296.github.io/healthcare-daily-/days/YYYY-MM-DD.html
- https://davidngo0296.github.io/healthcare-daily-/days/YYYY-MM-DD.md

`data.json` is the source of truth. `feed.md` and `days/` are generated. Every day’s full posts are also written into `index.html`, so a non-JavaScript fetch of the page still contains the text, links, dates, counts, and topics.

## Add a new day

1. Edit `data.json`. Insert the new day at the start of the `days` array (newest first):

```json
{
  "date": "YYYY-MM-DD",
  "posts": []
}
```

2. Each post object uses the original wording and numbers:

- `rank` (integer)
- `author` (string, including `@`)
- `url` (string, the X post URL)
- `date` (string, the post time in ICT, for example `2026-12-04 13:00 ICT`)
- `likes`, `reposts`, `bookmarks` (integers)
- `topics` (array of strings)
- `text` (string, the full post, with its original line breaks)

3. Rebuild, then commit `data.json` and the generated files:

```bash
python3 scripts/build.py
```

`scripts/build.py` only uses the Python 3 standard library. It reads `data.json` and rewrites `index.html`, `feed.md`, `days/`, and `.nojekyll`. It does not edit `data.json`. Do not hand-edit the generated HTML or Markdown.
