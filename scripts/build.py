#!/usr/bin/env python3
"""Build the static US Healthcare & Cash-Pay Pharmacy daily archive from data.json.

Reads ``data.json`` at the repository root and writes:

- index.html
- feed.md
- days/YYYY-MM-DD.html
- days/YYYY-MM-DD.md
- .nojekyll

The script uses only the Python 3 standard library. It does not modify data.json.

Run from anywhere:

    python3 scripts/build.py
"""

from __future__ import annotations

import calendar
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data.json"
DAYS_DIR = ROOT / "days"
SITE = "https://davidngo0296.github.io/healthcare-daily-"
TITLE = "US Healthcare & Cash-Pay Pharmacy: Daily Top 10 X Posts"
DESCRIPTION = (
    "The daily top 10 X posts on US cash-pay pharmacy, telehealth, "
    "Rx pricing and PBMs, employer benefits, GLP-1s, regulation, "
    "and AI distribution."
)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ICT_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) ICT$")
DAY_FILE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\.(html|md)$")
POST_INT_FIELDS = ("rank", "likes", "reposts", "bookmarks")
WEEKDAYS = (
    ("Sunday", "Su"),
    ("Monday", "Mo"),
    ("Tuesday", "Tu"),
    ("Wednesday", "We"),
    ("Thursday", "Th"),
    ("Friday", "Fr"),
    ("Saturday", "Sa"),
)

CSS = """
:root {
  color-scheme: light;
  --bg: #f3efe6;
  --surface: #fffdf8;
  --ink: #1c1915;
  --muted: #5e584e;
  --line: #e0d6c6;
  --accent: #b8431f;
  --accent-ink: #fff8f4;
  --chip: #efe4d4;
  --glow: rgba(184, 67, 31, 0.14);
  --shadow: 0 1px 0 rgba(28, 25, 21, 0.04), 0 16px 40px rgba(80, 52, 24, 0.06);
  --serif: "Iowan Old Style", Palatino, "Palatino Linotype", "Liberation Serif", Georgia, serif;
  --sans: "Avenir Next", "Segoe UI", "Liberation Sans", "Noto Sans", sans-serif;
  --mono: "JetBrains Mono", "Cascadia Code", ui-monospace, "Liberation Mono", monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --bg: #12110f;
    --surface: #1c1a17;
    --ink: #f4efe6;
    --muted: #b7ae9f;
    --line: #3a342c;
    --accent: #e08a5c;
    --accent-ink: #1a100c;
    --chip: #2c261f;
    --glow: rgba(224, 138, 92, 0.16);
    --shadow: 0 1px 0 rgba(255, 247, 237, 0.04), 0 16px 40px rgba(0, 0, 0, 0.35);
  }
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background:
    radial-gradient(980px 420px at 0% -10%, var(--glow), transparent 55%),
    var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 16px;
  line-height: 1.5;
}
::selection { background: var(--accent); color: var(--accent-ink); }
a { color: var(--accent); text-underline-offset: 0.16em; }
a:visited { color: var(--accent); }
.skip {
  position: absolute;
  left: 0.75rem;
  top: -3.5rem;
  background: var(--ink);
  color: var(--bg);
  padding: 0.4rem 0.7rem;
  border-radius: 8px;
  z-index: 3;
}
.skip:focus { top: 0.75rem; }
.wrap {
  width: min(1120px, calc(100% - 2rem));
  margin-inline: auto;
}
.site-header { padding: 2.4rem 0 1.4rem; }
.eyebrow {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin: 0 0 0.55rem;
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}
.eyebrow a { color: inherit; text-decoration: none; }
.eyebrow a:hover { text-decoration: underline; }
.mark { flex: none; display: block; }
h1 {
  margin: 0;
  font-family: var(--serif);
  font-size: clamp(1.85rem, 4vw, 2.75rem);
  font-weight: 600;
  letter-spacing: -0.025em;
  line-height: 1.12;
}
.lede {
  max-width: 42rem;
  margin: 0.8rem 0 0;
  color: var(--muted);
  font-size: 1.05rem;
}
.machine-links {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-top: 1.15rem;
}
.machine-links a {
  display: inline-flex;
  align-items: center;
  background: var(--ink);
  color: var(--bg);
  text-decoration: none;
  font-family: var(--mono);
  font-size: 0.88rem;
  font-weight: 700;
  padding: 0.48rem 0.85rem;
  border-radius: 999px;
}
.machine-links a:hover { background: var(--accent); color: var(--accent-ink); }
.machine-hint {
  margin: 0.6rem 0 0;
  color: var(--muted);
  font-size: 0.88rem;
}
.layout {
  display: grid;
  grid-template-columns: 292px minmax(0, 1fr);
  gap: 1.25rem;
  align-items: start;
  padding-bottom: 2.5rem;
}
.aside {
  position: sticky;
  top: 1rem;
  max-height: calc(100vh - 2rem);
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}
.panel {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 0.9rem 0.9rem 1rem;
  box-shadow: var(--shadow);
}
.panel h2 {
  margin: 0 0 0.7rem;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.picker { display: none; margin-bottom: 0.85rem; }
html.js .picker { display: block; }
.picker label {
  display: block;
  margin-bottom: 0.3rem;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
select {
  width: 100%;
  font: inherit;
  color: var(--ink);
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 0.45rem 0.55rem;
}
.day-nav ul {
  list-style: none;
  padding: 0;
  margin: 0;
  max-height: 11rem;
  overflow: auto;
}
.day-nav a {
  display: block;
  text-decoration: none;
  color: var(--ink);
  padding: 0.32rem 0.45rem;
  border-radius: 8px;
  font-variant-numeric: tabular-nums;
}
.day-nav a:hover { background: var(--chip); }
.day-nav a[aria-current="date"] { background: var(--chip); font-weight: 700; }
.legend {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0.75rem 0 0;
  color: var(--muted);
  font-size: 0.78rem;
}
.swatch {
  width: 0.85rem;
  height: 0.85rem;
  border-radius: 4px;
  background: var(--accent);
  display: inline-block;
}
.calendar {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  margin-top: 0.35rem;
}
.calendar + .calendar { margin-top: 1rem; }
.calendar caption {
  caption-side: top;
  text-align: left;
  font-weight: 700;
  padding-bottom: 0.35rem;
}
.calendar th {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
  padding: 0.15rem 0 0.3rem;
  text-align: center;
}
.calendar td { text-align: center; padding: 2px; height: 2.15rem; }
.cal-day {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 1.95rem;
  border-radius: 8px;
  color: var(--muted);
  text-decoration: none;
  font-variant-numeric: tabular-nums;
}
a.cal-day.has-posts {
  background: var(--accent);
  color: var(--accent-ink);
  font-weight: 700;
}
a.cal-day.has-posts:hover { filter: brightness(1.08); }
a.cal-day[aria-current="date"] {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}
.noscript-note {
  margin: 0 0 1rem;
  padding: 0.7rem 0.85rem;
  background: var(--chip);
  border-radius: 12px;
}
.day-panel { display: block; }
html.js .day-panel { display: none; }
html.js .day-panel.is-selected { display: block; }
.day-panel { scroll-margin-top: 1rem; }
.day-header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.45rem 1rem;
  margin-bottom: 0.9rem;
}
.day-header:has(.archive-name) {
  flex-direction: column;
  align-items: flex-start;
  gap: 0.2rem 1rem;
}
.day-header h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: clamp(1.6rem, 3vw, 2.1rem);
  font-weight: 600;
  letter-spacing: -0.03em;
}
.day-count { margin: 0; color: var(--muted); }
.day-files { display: flex; flex-wrap: wrap; gap: 0.35rem 0.9rem; margin: 0; }
.archive-name { margin: 0; font-size: 0.92rem; }
.post-list { display: flex; flex-direction: column; gap: 0.9rem; }
.post {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 1.05rem 1.15rem 1.15rem;
  box-shadow: var(--shadow);
}
.post-head {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 0.35rem 0.9rem;
  align-items: center;
}
.rank { margin: 0; min-width: 3.4rem; }
.rank-label {
  display: block;
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.rank-num {
  font-family: var(--serif);
  font-size: 1.95rem;
  line-height: 1;
  color: var(--accent);
}
.author { margin: 0; font-size: 1.08rem; font-weight: 700; }
.author a { color: var(--ink); text-decoration: none; }
.author a:hover, .author a:focus-visible { text-decoration: underline; }
.posted { margin: 0.12rem 0 0; color: var(--muted); font-size: 0.9rem; }
.x-link {
  justify-self: end;
  text-decoration: none;
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--accent);
  border: 1px solid var(--accent);
  border-radius: 999px;
  padding: 0.32rem 0.7rem;
  white-space: nowrap;
}
.x-link:hover { background: var(--accent); color: var(--accent-ink); }
.permalink {
  margin: 0.75rem 0 0;
  font-family: var(--mono);
  font-size: 0.78rem;
  overflow-wrap: anywhere;
}
.permalink a { color: var(--muted); }
.metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem 1.1rem;
  list-style: none;
  padding: 0;
  margin: 0.75rem 0 0;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.metrics strong { color: var(--ink); font-weight: 700; }
.topic-label {
  margin: 0.85rem 0 0;
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.topics {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  list-style: none;
  padding: 0;
  margin: 0.4rem 0 0;
}
.topics li {
  background: var(--chip);
  color: var(--ink);
  border-radius: 999px;
  padding: 0.16rem 0.6rem;
  font-size: 0.8rem;
}
.post-text {
  margin: 0.9rem 0 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  line-height: 1.6;
}
.fact-check {
  margin: 0.9rem 0 0;
  padding: 0.85rem 1rem;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  overflow-wrap: anywhere;
}
.fact-check-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem 0.65rem;
}
.fact-check-label { font-weight: 700; }
.fact-check-verdict {
  display: inline-block;
  border: 1px solid currentColor;
  border-radius: 999px;
  padding: 0.1rem 0.6rem;
  font-size: 0.8rem;
  font-weight: 700;
}
.verdict-verified { color: #145c2e; background: #dcf5e3; }
.verdict-mostly-accurate { color: #174a8b; background: #dceafe; }
.verdict-mixed { color: #704b00; background: #fff0b8; }
.verdict-unverified { color: #444444; background: #e8e8e8; }
.verdict-false { color: #9b1c1c; background: #fde2e2; }
.fact-check-summary {
  margin: 0.65rem 0 0;
  white-space: pre-wrap;
  line-height: 1.6;
}
.fact-check-sources {
  margin: 0.65rem 0 0;
  font-size: 0.9rem;
  line-height: 1.7;
}
@media (prefers-color-scheme: dark) {
  .verdict-verified { color: #a6edb8; background: #173b24; }
  .verdict-mostly-accurate { color: #b3d4ff; background: #1b3152; }
  .verdict-mixed { color: #ffe08a; background: #44350e; }
  .verdict-unverified { color: #dddddd; background: #3b3b3b; }
  .verdict-false { color: #ffb8b8; background: #4d1d1d; }
}
.pager {
  display: flex;
  flex-wrap: wrap;
  gap: 0.8rem 1.2rem;
  margin: 0 0 1rem;
}
.site-footer {
  border-top: 1px solid var(--line);
  padding: 1.15rem 0 2rem;
  color: var(--muted);
  font-size: 0.86rem;
}
.site-footer p { margin: 0.2rem 0; }
.empty {
  background: var(--surface);
  border: 1px dashed var(--line);
  border-radius: 16px;
  padding: 1rem;
}
a:focus-visible, select:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
@media (max-width: 860px) {
  .layout { grid-template-columns: 1fr; }
  .aside { position: static; max-height: none; overflow: visible; }
}
@media (max-width: 560px) {
  .post-head { grid-template-columns: auto minmax(0, 1fr); }
  .x-link { grid-column: 1 / -1; justify-self: start; }
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
}
@media print {
  body { background: white; color: black; }
  .aside, .skip, .machine-links { display: none !important; }
  .day-panel { display: block !important; }
  .post, .panel { box-shadow: none; }
}
"""

INDEX_SCRIPT = r"""
(function () {
  "use strict";

  var panels = Array.prototype.slice.call(document.querySelectorAll(".day-panel"));
  var links = Array.prototype.slice.call(document.querySelectorAll("[data-day-link]"));
  var picker = document.getElementById("day-picker");
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function dateFromHash() {
    var match = /^#day-(\d{4}-\d{2}-\d{2})$/.exec(window.location.hash);
    return match ? match[1] : "";
  }

  function known(date) {
    return panels.some(function (panel) {
      return panel.getAttribute("data-date") === date;
    });
  }

  function selectDay(date, options) {
    if (!known(date)) return;
    document.documentElement.setAttribute("data-day", date);
    panels.forEach(function (panel) {
      panel.classList.toggle("is-selected", panel.getAttribute("data-date") === date);
    });
    links.forEach(function (link) {
      var on = link.getAttribute("data-day-link") === date;
      if (on) link.setAttribute("aria-current", "date");
      else link.removeAttribute("aria-current");
    });
    if (picker && picker.value !== date) picker.value = date;
    var nextHash = "#day-" + date;
    if (options.history === "push" && window.location.hash !== nextHash) {
      history.pushState({ date: date }, "", nextHash);
    }
    if (options.scroll) {
      var current = document.getElementById("day-" + date);
      if (current) {
        current.scrollIntoView({
          behavior: reduceMotion ? "auto" : "smooth",
          block: "start"
        });
      }
    }
  }

  var hashed = dateFromHash();
  var latest = panels.length ? panels[0].getAttribute("data-date") : "";
  var initial = known(hashed) ? hashed : latest;
  if (initial) selectDay(initial, { scroll: Boolean(hashed) && known(hashed), history: "none" });

  document.addEventListener("click", function (event) {
    var target = event.target;
    if (!target || !target.closest) return;
    var link = target.closest("[data-day-link]");
    if (!link) return;
    event.preventDefault();
    selectDay(link.getAttribute("data-day-link"), { scroll: true, history: "push" });
  });

  if (picker) {
    picker.addEventListener("change", function () {
      selectDay(picker.value, { scroll: true, history: "push" });
    });
  }

  window.addEventListener("hashchange", function () {
    var date = dateFromHash();
    if (known(date)) selectDay(date, { scroll: true, history: "none" });
    else if (latest) selectDay(latest, { scroll: false, history: "none" });
  });
})();
"""


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def esc_text(value: object) -> str:
    return html.escape(str(value), quote=False)


def esc_attr(value: object) -> str:
    return html.escape(str(value), quote=True)


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def ict_datetime(value: str) -> str | None:
    match = ICT_RE.fullmatch(value)
    if not match:
        return None
    return f"{match.group(1)}T{match.group(2)}:00+07:00"


def long_date(iso: str) -> str:
    parsed = datetime.strptime(iso, "%Y-%m-%d")
    return f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"


def months_with_posts(dates: list[str]) -> list[tuple[int, int]]:
    months: list[tuple[int, int]] = []
    for date in sorted(dates, reverse=True):
        year, month, _day = (int(part) for part in date.split("-"))
        key = (year, month)
        if key not in months:
            months.append(key)
    return months


def load_days(path: Path) -> list[dict]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"missing {path}")
    except json.JSONDecodeError as exc:
        fail(f"{path.name} is not valid JSON: {exc}")
    if not isinstance(raw, dict) or not isinstance(raw.get("days"), list):
        fail('data.json must be an object with a "days" array')
    days = raw["days"]
    seen: set[str] = set()
    for index, day in enumerate(days):
        if not isinstance(day, dict):
            fail(f"days[{index}] must be an object")
        date = day.get("date")
        if not isinstance(date, str) or not DATE_RE.fullmatch(date):
            fail(f"days[{index}].date must be YYYY-MM-DD")
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            fail(f"days[{index}].date is not a real calendar date: {date}")
        if date in seen:
            fail(f"duplicate day date: {date}")
        seen.add(date)
        posts = day.get("posts")
        if not isinstance(posts, list):
            fail(f"{date} posts must be an array")
        for post_index, post in enumerate(posts):
            where = f"{date} posts[{post_index}]"
            if not isinstance(post, dict):
                fail(f"{where} must be an object")
            for field in ("author", "url", "date", "text"):
                if not isinstance(post.get(field), str):
                    fail(f"{where}.{field} must be a string")
            for field in POST_INT_FIELDS:
                if not is_int(post.get(field)):
                    fail(f"{where}.{field} must be an integer")
            topics = post.get("topics")
            if not isinstance(topics, list) or not all(isinstance(item, str) for item in topics):
                fail(f"{where}.topics must be an array of strings")
            if post.get("factCheck") is not None:
                validate_fact_check(post["factCheck"], f"{where}.factCheck")
    days.sort(key=lambda day: day["date"], reverse=True)
    return days


FACT_CHECK_VERDICTS = {
    "Verified": "verified",
    "Mostly Accurate": "mostly-accurate",
    "Mixed / Needs Context": "mixed",
    "Unverified": "unverified",
    "False / Misleading": "false",
}


def validate_fact_check(fact_check: object, where: str) -> None:
    if not isinstance(fact_check, dict):
        fail(f"{where} must be an object")
    verdict = fact_check.get("verdict")
    if not isinstance(verdict, str) or verdict not in FACT_CHECK_VERDICTS:
        fail(f"{where}.verdict must be one of: {', '.join(FACT_CHECK_VERDICTS)}")
    if not isinstance(fact_check.get("summary"), str):
        fail(f"{where}.summary must be a string")
    sources = fact_check.get("sources")
    if not isinstance(sources, list):
        fail(f"{where}.sources must be an array")
    for index, source in enumerate(sources):
        location = f"{where}.sources[{index}]"
        if not isinstance(source, dict):
            fail(f"{location} must be an object")
        for field in ("label", "url"):
            if not isinstance(source.get(field), str) or not source[field]:
                fail(f"{location}.{field} must be a non-empty string")
        url = source["url"]
        try:
            parsed = urlsplit(url)
        except ValueError:
            fail(f"{location}.url must be an HTTP or HTTPS URL")
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            fail(f"{location}.url must be an HTTP or HTTPS URL")


def render_fact_check(post: dict) -> str:
    if post.get("factCheck") is None:
        return ""
    fact_check = post["factCheck"]
    verdict = fact_check["verdict"]
    sources = fact_check["sources"]
    links = ", ".join(
        f'<a href="{esc_attr(source["url"])}" target="_blank" rel="noopener noreferrer">{esc_text(source["label"])}</a>'
        for source in sources
    )
    sources_html = ""
    if links:
        sources_html = (
            '\n            <p class="fact-check-sources"><strong>Sources:</strong> ' + links + "</p>"
        )
    return f"""
          <aside class="fact-check" aria-label="Fact check">
            <div class="fact-check-head">
              <span class="fact-check-label">Fact check</span>
              <span class="fact-check-verdict verdict-{FACT_CHECK_VERDICTS[verdict]}">{esc_text(verdict)}</span>
            </div>
            <p class="fact-check-summary">{esc_text(fact_check["summary"])}</p>{sources_html}
          </aside>"""


def esc_markdown(value: str) -> str:
    # Prevent fact-check text from being interpreted as raw HTML.
    return value.replace("<", "&lt;").replace(">", "&gt;")


def render_fact_check_markdown(post: dict) -> str:
    if post.get("factCheck") is None:
        return ""
    fact_check = post["factCheck"]
    links = []
    for source in fact_check["sources"]:
        label = esc_markdown(source["label"])
        for char in ("\\", "[", "]"):
            label = label.replace(char, "\\" + char)
        url = source["url"]
        for old, new in (
            (" ", "%20"),
            ('\n', "%0A"),
            ("\r", "%0D"),
            ("(", "%28"),
            (")", "%29"),
            ("<", "%3C"),
            (">", "%3E"),
        ):
            url = url.replace(old, new)
        links.append(f"[{label}]({url})")
    result = f'''
**Fact check ({fact_check["verdict"]})**

{esc_markdown(fact_check["summary"])}
'''
    if links:
        result += "\n**Sources:** " + ", ".join(links) + "\n"
    return result


def post_count_label(count: int) -> str:
    return "1 post" if count == 1 else f"{count} posts"


def md_fence(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    bar = "`" * max(3, longest + 1)
    return f"{bar}text\n{text}\n{bar}"


def render_post(post: dict, day: str) -> str:
    url = post["url"]
    author = post["author"]
    posted = post["date"]
    machine_date = ict_datetime(posted)
    time_open = "<time"
    if machine_date:
        time_open += f' datetime="{esc_attr(machine_date)}"'
    time_html = f"{time_open}>{esc_text(posted)}</time>"
    topics = post["topics"]
    topic_html = ""
    if topics:
        items = "\n".join(f"            <li>{esc_text(topic)}</li>" for topic in topics)
        topic_html = f"""
          <p class="topic-label">Topics</p>
          <ul class="topics">
{items}
          </ul>"""
    return f"""        <article class="post" id="post-{esc_attr(day)}-rank-{post["rank"]}" data-rank="{post["rank"]}" data-author="{esc_attr(author)}" data-likes="{post["likes"]}" data-reposts="{post["reposts"]}" data-bookmarks="{post["bookmarks"]}">
          <header class="post-head">
            <p class="rank"><span class="rank-label">Rank</span> <span class="rank-num">{post["rank"]}</span></p>
            <div class="post-who">
              <h3 class="author"><a href="{esc_attr(url)}">{esc_text(author)}</a></h3>
              <p class="posted">Posted {time_html}</p>
            </div>
            <a class="x-link" href="{esc_attr(url)}">Open on X</a>
          </header>
          <p class="permalink"><a href="{esc_attr(url)}">{esc_text(url)}</a></p>
          <ul class="metrics">
            <li><strong>{post["likes"]}</strong> likes</li>
            <li><strong>{post["reposts"]}</strong> reposts</li>
            <li><strong>{post["bookmarks"]}</strong> bookmarks</li>
          </ul>{topic_html}
          <div class="post-text">{esc_text(post["text"])}</div>{render_fact_check(post)}
        </article>"""


def render_posts(day: dict) -> str:
    return "\n".join(render_post(post, day["date"]) for post in day["posts"])


def render_calendars(dates: list[str], selected: str, href_for) -> str:
    if not dates:
        return '<p class="legend">No dates yet.</p>'
    available = set(dates)
    cal = calendar.Calendar(firstweekday=calendar.SUNDAY)
    blocks: list[str] = []
    head = "".join(
        f'<th scope="col"><abbr title="{name}">{label}</abbr></th>'
        for name, label in WEEKDAYS
    )
    for year, month in months_with_posts(dates):
        rows: list[str] = []
        for week in cal.monthdayscalendar(year, month):
            cells: list[str] = []
            for day_num in week:
                if day_num == 0:
                    cells.append('<td class="is-out"></td>')
                    continue
                iso = f"{year:04d}-{month:02d}-{day_num:02d}"
                if iso in available:
                    current = ' aria-current="date"' if iso == selected else ""
                    cells.append(
                        "<td>"
                        f'<a class="cal-day has-posts" href="{esc_attr(href_for(iso))}" '
                        f'data-day-link="{iso}"{current} '
                        f'aria-label="{esc_attr(long_date(iso))}, has a top 10 list">{day_num}</a>'
                        "</td>"
                    )
                else:
                    cells.append(f'<td><span class="cal-day">{day_num}</span></td>')
            rows.append("              <tr>" + "".join(cells) + "</tr>")
        caption = f"{calendar.month_name[month]} {year}"
        body = "\n".join(rows)
        blocks.append(
            f"""          <table class="calendar">
            <caption>{caption}</caption>
            <thead>
              <tr>{head}</tr>
            </thead>
            <tbody>
{body}
            </tbody>
          </table>"""
        )
    return "\n".join(blocks)


def render_day_list(days: list[dict], selected: str, href_for) -> str:
    if not days:
        return "<p>No days yet.</p>"
    items = []
    for day in days:
        date = day["date"]
        current = ' aria-current="date"' if date == selected else ""
        label = f'{date} · {post_count_label(len(day["posts"]))}'
        items.append(
            f'            <li><a href="{esc_attr(href_for(date))}" data-day-link="{date}"{current}>{esc_text(label)}</a></li>'
        )
    return """          <nav class="day-nav" aria-label="Archived days">
            <ul>
{items}
            </ul>
          </nav>""".replace("{items}", "\n".join(items))


def index_hash_css(dates: list[str]) -> str:
    rules: list[str] = []
    for date in dates:
        rules.append(f'    html.js[data-day="{date}"] .day-panel {{ display: none; }}')
        rules.append(f'    html.js[data-day="{date}"] #day-{date} {{ display: block; }}')
    return "\n".join(rules)


def render_document(
    *,
    title: str,
    description: str,
    root: str,
    canonical: str,
    body: str,
    extra_css: str = "",
    include_script: bool = False,
) -> str:
    boot = (
        "  <script>document.documentElement.classList.add(\"js\");"
        "(function(){var m=/^#day-(\\d{4}-\\d{2}-\\d{2})$/.exec(location.hash);"
        "if(m)document.documentElement.setAttribute(\"data-day\",m[1]);})();"
        "</script>\n"
        if include_script
        else ""
    )
    script = f"  <script>\n{INDEX_SCRIPT}\n  </script>\n" if include_script else ""
    css = CSS if not extra_css else CSS + "\n" + extra_css + "\n"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc_text(title)}</title>
  <meta name="description" content="{esc_attr(description)}">
  <link rel="canonical" href="{esc_attr(canonical)}">
  <link rel="alternate" type="application/json" href="{esc_attr(root + "data.json")}" title="JSON archive">
  <link rel="alternate" type="text/markdown" href="{esc_attr(root + "feed.md")}" title="Markdown feed">
  <style>
{css}  </style>
{boot}</head>
<body>
{body}
{script}</body>
</html>
"""


def site_header(*, root: str, eyebrow: str, heading: str, lede: str) -> str:
    return f"""  <header class="site-header">
    <div class="wrap">
      <p class="eyebrow">{eyebrow}</p>
      <h1>{heading}</h1>
      <p class="lede">{lede}</p>
      <nav class="machine-links" aria-label="Machine-readable files">
        <a href="{esc_attr(root)}data.json">data.json</a>
        <a href="{esc_attr(root)}feed.md">feed.md</a>
      </nav>
      <p class="machine-hint">data.json and feed.md are plain files for programmatic readers. This page’s HTML already includes every post in full.</p>
    </div>
  </header>"""


MARK = """<svg class="mark" viewBox="0 0 32 32" width="22" height="22" aria-hidden="true">
        <rect x="4.5" y="4.5" width="23" height="23" rx="6" fill="none" stroke="currentColor" stroke-width="1.7"/>
        <path d="M16 10v12M10 16h12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>
      </svg>"""


def site_footer(root: str) -> str:
    return f"""  <footer class="site-footer">
    <div class="wrap">
      <p>Post text is reproduced verbatim from <a href="{esc_attr(root)}data.json">data.json</a>. Dates are Indochina Time (ICT, UTC+7).</p>
      <p><a href="{esc_attr(root)}feed.md">feed.md</a> is the Markdown archive of the same posts.</p>
    </div>
  </footer>"""


def render_index(days: list[dict]) -> str:
    selected = days[0]["date"] if days else ""

    def href_for(date: str) -> str:
        return f"#day-{date}"

    options = []
    for day in days:
        date = day["date"]
        picked = " selected" if date == selected else ""
        label = f'{date} · {post_count_label(len(day["posts"]))}'
        options.append(f'              <option value="{date}"{picked}>{esc_text(label)}</option>')
    if days:
        picker = f"""            <div class="picker">
              <label for="day-picker">Select a day</label>
              <select id="day-picker">
{chr(10).join(options)}
              </select>
            </div>"""
        day_sections = []
        for day in days:
            date = day["date"]
            selected_class = " is-selected" if date == selected else ""
            posts = render_posts(day)
            day_sections.append(
                f"""        <section class="day-panel{selected_class}" id="day-{date}" data-date="{date}">
          <header class="day-header">
            <h2><time datetime="{date}">{date}</time></h2>
            <p class="day-count">{esc_text(post_count_label(len(day["posts"])))}</p>
            <p class="day-files"><a href="days/{date}.html">Day page</a><a href="days/{date}.md">Day markdown</a></p>
          </header>
          <div class="post-list">
{posts}
          </div>
        </section>"""
            )
        days_html = "\n".join(day_sections)
    else:
        picker = ""
        days_html = '        <p class="empty">No days are in data.json yet.</p>'

    archived = "1 day archived." if len(days) == 1 else f"{len(days)} days archived."
    body = f"""  <a class="skip" href="#days">Skip to posts</a>
{site_header(root="", eyebrow=MARK + " Daily archive", heading=esc_text(TITLE), lede=esc_text(DESCRIPTION))}
  <div class="wrap layout">
    <aside class="aside">
      <section class="panel" aria-labelledby="days-heading">
        <h2 id="days-heading">Days</h2>
{picker}
{render_day_list(days, selected, href_for)}
        <p class="legend">{esc_text(archived)}</p>
      </section>
      <section class="panel" aria-labelledby="cal-heading">
        <h2 id="cal-heading">Calendar</h2>
{render_calendars([day["date"] for day in days], selected, href_for)}
        <p class="legend"><span class="swatch" aria-hidden="true"></span> Date with a list</p>
      </section>
    </aside>
    <main id="days">
      <noscript>
        <style>
          .day-panel {{ display: block !important; }}
        </style>
        <p class="noscript-note">Every archived day is expanded below, newest first, with the full text of each post.</p>
      </noscript>
{days_html}
    </main>
  </div>
{site_footer("")}"""
    return render_document(
        title=TITLE,
        description=DESCRIPTION,
        root="",
        canonical=SITE + "/",
        body=body,
        extra_css=index_hash_css([day["date"] for day in days]),
        include_script=bool(days),
    )


def render_day_page(day: dict, days: list[dict]) -> str:
    date = day["date"]
    index = next(i for i, item in enumerate(days) if item["date"] == date)
    newer = days[index - 1]["date"] if index > 0 else None
    older = days[index + 1]["date"] if index + 1 < len(days) else None
    pager_links = []
    if newer:
        pager_links.append(f'<a href="{newer}.html">Newer day · {newer}</a>')
    if older:
        pager_links.append(f'<a href="{older}.html">Older day · {older}</a>')
    pager = f'      <nav class="pager" aria-label="Adjacent days">{"".join(pager_links)}</nav>\n' if pager_links else ""

    def href_for(iso: str) -> str:
        return f"{iso}.html"

    heading = f'<time datetime="{date}">{date}</time>'
    lede = f"Top 10 archive for this date. {esc_text(DESCRIPTION)}"
    eyebrow = f'{MARK} <a href="../index.html">All days</a>'
    body = f"""  <a class="skip" href="#days">Skip to posts</a>
{site_header(root="../", eyebrow=eyebrow, heading=heading, lede=lede)}
  <div class="wrap layout">
    <aside class="aside">
      <section class="panel" aria-labelledby="days-heading">
        <h2 id="days-heading">Days</h2>
{render_day_list(days, date, href_for)}
      </section>
      <section class="panel" aria-labelledby="cal-heading">
        <h2 id="cal-heading">Calendar</h2>
{render_calendars([item["date"] for item in days], date, href_for)}
        <p class="legend"><span class="swatch" aria-hidden="true"></span> Date with a list</p>
      </section>
    </aside>
    <main id="days">
{pager}      <section class="day-panel is-selected" id="day-{date}" data-date="{date}">
        <header class="day-header">
          <p class="archive-name"><a href="../index.html#day-{date}">{esc_text(TITLE)}</a></p>
          <p class="day-count">{esc_text(post_count_label(len(day["posts"])))}</p>
          <p class="day-files"><a href="{date}.md">Day markdown</a><a href="../index.html#day-{date}">Back to index</a></p>
        </header>
        <div class="post-list">
{render_posts(day)}
        </div>
      </section>
    </main>
  </div>
{site_footer("../")}"""
    return render_document(
        title=f"{date} · {TITLE}",
        description=f"{date}. {DESCRIPTION}",
        root="../",
        canonical=f"{SITE}/days/{date}.html",
        body=body,
    )


def render_post_markdown(post: dict) -> str:
    topics = ", ".join(post["topics"]) if post["topics"] else "(none)"
    return f"""### Rank {post["rank"]} · {post["author"]}

- Author: {post["author"]}
- Link: {post["url"]}
- Date (ICT): {post["date"]}
- Likes: {post["likes"]}
- Reposts: {post["reposts"]}
- Bookmarks: {post["bookmarks"]}
- Topics: {topics}

#### Full post text

{md_fence(post["text"])}
{render_fact_check_markdown(post)}"""


def render_feed(days: list[dict]) -> str:
    toc = "\n".join(f"- [{day['date']}](#{day['date']})" for day in days) or "- (none yet)"
    sections = []
    for day in days:
        posts = "\n".join(render_post_markdown(post) for post in day["posts"])
        sections.append(
            f"""## {day["date"]}

- HTML: {SITE}/days/{day["date"]}.html
- Markdown: {SITE}/days/{day["date"]}.md
- Posts: {len(day["posts"])}

{posts}"""
        )
    body = "\n".join(sections) if sections else "No days are in data.json yet.\n"
    return f"""# {TITLE}

{DESCRIPTION}

Newest day first. Each fenced block is the original post text, verbatim. The newline that closes a fence is fence syntax, not part of the post.

- Site: {SITE}/
- JSON: {SITE}/data.json
- Markdown: {SITE}/feed.md

## Days

{toc}

{body}"""


def render_day_markdown(day: dict) -> str:
    date = day["date"]
    posts = "\n".join(render_post_markdown(post) for post in day["posts"])
    return f"""# {date}

{DESCRIPTION}

Newest posts are ordered as ranked in the source data. Each fenced block is the original post text, verbatim.

- Site: {SITE}/
- All days (JSON): {SITE}/data.json
- All days (Markdown): {SITE}/feed.md
- This day (HTML): {SITE}/days/{date}.html
- This day (Markdown): {SITE}/days/{date}.md

{posts}"""


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {path.relative_to(ROOT)}")


def build() -> None:
    days = load_days(DATA_PATH)
    write(ROOT / "index.html", render_index(days))
    write(ROOT / "feed.md", render_feed(days))
    DAYS_DIR.mkdir(parents=True, exist_ok=True)
    expected: set[str] = set()
    for day in days:
        date = day["date"]
        html_name = f"{date}.html"
        md_name = f"{date}.md"
        expected.add(html_name)
        expected.add(md_name)
        write(DAYS_DIR / html_name, render_day_page(day, days))
        write(DAYS_DIR / md_name, render_day_markdown(day))
    for path in sorted(DAYS_DIR.iterdir()):
        if path.is_file() and DAY_FILE_RE.fullmatch(path.name) and path.name not in expected:
            path.unlink()
            print(f"removed {path.relative_to(ROOT)}")
    nojekyll = ROOT / ".nojekyll"
    nojekyll.write_bytes(b"")
    print("wrote .nojekyll")


if __name__ == "__main__":
    build()
