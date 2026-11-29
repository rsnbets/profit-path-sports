#!/usr/bin/env python3
"""Site-wide pass, Ship 1. Idempotent.
  - Page titles (and og/twitter titles): no em dashes, no "lock".
  - One footer line on every page: Math, not picks. plus the ship-list links.
Run from the repo root:  python3 scripts/site_pass.py
"""
import glob, re

SKIP = {"brand-kit.html", "brand-brief-v2.html", "logo-test.html", "account.html"}
FOOT = ('© 2026 PROFITPATH Sports · Math, not picks. · <a href="/index.html">Home</a> · '
        '<a href="/price-boards.html">Cards</a> · '
        '<a href="/disclaimer.html">Disclaimer</a> · <a href="/privacy.html">Privacy</a> · '
        '<a href="/affiliate-disclosure.html">Affiliate Disclosure</a>')
# Boards say where the numbers come from.
SOURCE = {
    "nfl-player.html": "Stats from nflverse. Lines from the PPS NFL odds feed.",
    "nfl-hot-streaks.html": "Stats from nflverse. Lines from the PPS NFL odds feed.",
    "nba-player.html": "Stats from ESPN. Lines from the PPS NBA odds feed.",
    "nba-slate.html": "Stats from ESPN. Lines from the PPS NBA odds feed.",
    "nba-hot-streaks.html": "Stats from ESPN.",
}
RETITLE = {
    "Hedge Calculator — Lock In Your Result": "Hedge Calculator: Size the Other Side",
    "Arbitrage Calculator — Lock Guaranteed Profit": "Arbitrage Calculator: Stakes for Both Sides",
}
BRAND_TAIL = re.compile(r"\s+—\s+(?:Profit Path|PROFITPATH) Sports\s*$")


def fix_title(t):
    for a, b in RETITLE.items():
        t = t.replace(a, b)
    t = BRAND_TAIL.sub(" | PROFITPATH Sports", t)
    if "—" in t:
        head, rest = t.split("—", 1)
        t = head.rstrip() + ": " + rest.lstrip().replace(" — ", ", ").replace("—", ", ")
    return t


def sweep(path):
    s = open(path, encoding="utf-8").read()
    o = s
    s = re.sub(r"(<title>)(.*?)(</title>)", lambda m: m.group(1) + fix_title(m.group(2)) + m.group(3), s, count=1, flags=re.S)
    s = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")([^"]*)(")',
               lambda m: m.group(1) + fix_title(m.group(2)) + m.group(3), s)
    if path not in SKIP:
        line = re.compile(r"(?:©|&copy;)\s*20\d\d\s+(?:PROFITPATH|Profit Path) Sports[^\n]*?(?=</div>|</p>|</footer>|\n)")
        if line.search(s):
            s = line.sub(lambda m: FOOT, s, count=1)
        elif 'class="pps-footer"' not in s:
            note = SOURCE.get(path)
            extra = f'\n  <div class="pps-footer-note">{note}</div>' if note else ""
            s = s.replace("</body>", f'<div class="pps-footer">\n  {FOOT}{extra}\n</div>\n</body>', 1)
    if s != o:
        open(path, "w", encoding="utf-8").write(s)
        return True
    return False


if __name__ == "__main__":
    pages = sorted(glob.glob("*.html"))
    print(sum(sweep(p) for p in pages), "of", len(pages), "pages changed")
