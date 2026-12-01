#!/usr/bin/env python3
"""Sitewide nav sweep. Rewrites the marker-delimited sidebar (mobile drawer)
and topbar blocks on every page from the one template below. Idempotent.

    python3 scripts/nav_sweep.py

Home, Tools, Calculators, Coming Soon, Log in (Rob, 2026-11-28).
Learn and Pro are reached from coming-soon.html.
Tools and Calculators are plain links to the two hub pages (Rob, 2026-11-28);
the lists of individual tools live on tools.html and calculators.html.
CALCS / SOON / BOARDS below are kept as the record of what is listed there.
"""
import glob, re, sys

CALCS = [
    ("/bet-x-ray.html", "Bet X-Ray"),
    ("/odds_calculator.html", "Odds Converter"),
    ("/devig_calculator.html", "Devig"),
    ("/ev-calculator.html", "EV Calculator"),
    ("/kelly-calculator.html", "Kelly"),
    ("/hedge-calculator.html", "Hedge"),
    ("/arb-calculator.html", "Arbitrage"),
    ("/parlay-calculator.html", "Parlay"),
    ("/round-robin-calculator.html", "Round Robin"),
    ("/bonus-converter.html", "Bonus Bet Converter"),
]
# Not finished. Shown in the menu as plain text with no link (Rob, 2026-11-28).
# The pages stay reachable by URL. To relaunch one, move its line back into CALCS.
# Percent Odds is unlisted (2026-12-01): the Odds Converter takes percent and cents now.
# Its page comes back under a new name later. Do not add it to SOON.
SOON = [
    ("/bet-tracker.html", "Bet Tracker"),
    ("/dfs-slip-checker.html", "DFS Slip Checker"),
    ("/consensus-calculator.html", "Consensus Devig"),
    ("/middle-calculator.html", "Middle"),
    ("/long-run-simulator.html", "Long Run Simulator"),
]
# In-season boards only. MLB boards come back in March.
BOARDS = [
    ("/nfl-player.html", "NFL Prop Finder", False),
    ("/nfl-hot-streaks.html", "NFL Streak Scanner", False),
    ("https://nfl-ev-sigma.vercel.app/all.html", "All Sports EV Board", True),
]

# Pages that belong to the Tools hub (the nav lights up Tools on them).
TOOL_PAGES = ["/nfl-player.html", "/nfl-slate.html", "/nfl-hot-streaks.html", "/nba-player.html", "/nba-slate.html", "/nba-hot-streaks.html"]

# Pages that carry no shared nav on purpose (dev pages, the account page, pick'em's own header).
SKIP = {"brand-kit.html", "brand-brief-v2.html", "logo-test.html", "account.html"}

SB_START, SB_END = "<!-- ═══ SIDEBAR NAVIGATION ═══ -->", "<!-- ═══ END SIDEBAR ═══ -->"
TB_START, TB_END = "<!-- ═══ TOPBAR NAVIGATION ═══ -->", "<!-- ═══ END TOPBAR ═══ -->"
BURGER = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M2 4h12M2 8h12M2 12h12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'


def board_link(cls, href, name, ext):
    if ext:
        return f'<a{cls} href="{href}" target="_blank" rel="noopener">{name} ↗ <span class="nav-ext">external site</span></a>'
    return f'<a{cls} href="{href}">{name}</a>'


def sidebar():
    return f"""{SB_START}
<button class="pps-sidebar-toggle" aria-label="Toggle navigation" id="ppsSidebarToggle">
  {BURGER}
</button>
<aside class="pps-sidebar" id="ppsSidebar">
  <div class="pps-sidebar-inner">
    <a class="pps-sidebar-brand" href="/index.html" aria-label="PROFITPATH Sports, home">
      <img src="/images/profitpath-wordmark.svg" alt="PROFITPATH Sports" class="pps-sidebar-logo">
    </a>
    <nav class="pps-sidebar-nav">
      <a class="pps-nav-link" href="/index.html">Home</a>
      <a class="pps-nav-link" href="/tools.html">Tools</a>
      <a class="pps-nav-link" href="/calculators.html">Calculators</a>
      <a class="pps-nav-link" href="/coming-soon.html">Coming Soon</a>
      <a class="pps-nav-link nav-disabled" aria-disabled="true" title="Not open yet">Log in</a>
    </nav>
  </div>
</aside>
{SB_END}"""


def topbar(below_hero):
    attr = " data-below-hero" if below_hero else ""
    import json
    calc_paths = json.dumps([h for h, _ in CALCS])
    tool_paths = json.dumps(TOOL_PAGES)
    return f"""{TB_START}
<nav class="pps-topbar" id="ppsTopbar"{attr}>
  <div class="pps-topbar-inner">
    <button class="tb-burger" aria-label="Open menu" onclick="event.stopPropagation();document.body.classList.toggle('pps-sidebar-open')">
      {BURGER}
    </button>
    <a class="tb-brand" href="/index.html"><img src="/images/profitpath-wordmark.svg" alt="PROFITPATH Sports"></a>
    <div class="tb-links">
      <a class="tb-link" href="/index.html">Home</a>
      <a class="tb-link" href="/tools.html">Tools</a>
      <a class="tb-link" href="/calculators.html">Calculators</a>
      <a class="tb-link" href="/coming-soon.html">Coming Soon</a>
      <a class="tb-link nav-disabled" aria-disabled="true" title="Not open yet">Log in</a>
    </div>
  </div>
</nav>
<script>
(function () {{
  var bar = document.getElementById('ppsTopbar');
  if (!bar) return;
  var closeMenus = function () {{
    document.querySelectorAll('.tb-item.open').forEach(function (o) {{ o.classList.remove('open'); }});
  }};
  document.querySelectorAll('.tb-item > button').forEach(function (btn) {{
    btn.addEventListener('click', function (e) {{
      e.stopPropagation();
      var item = btn.parentElement;
      var wasOpen = item.classList.contains('open');
      closeMenus();
      if (!wasOpen) item.classList.add('open');
    }});
  }});
  document.addEventListener('click', function (e) {{
    closeMenus();
    /* Phone drawer: a tap outside it closes it. */
    var sb = document.getElementById('ppsSidebar');
    if (window.innerWidth <= 900 && sb && !sb.contains(e.target)) document.body.classList.remove('pps-sidebar-open');
  }});
  document.addEventListener('keydown', function (e) {{
    if (e.key === 'Escape') {{ closeMenus(); document.body.classList.remove('pps-sidebar-open'); }}
  }});
  /* Mark the current page in the bar and the drawer; open its drawer group. */
  var path = window.location.pathname.replace(/\/$/, '') || '/index.html';
  if (path.indexOf('.') === -1) path += '.html';
  document.querySelectorAll('.pps-sidebar a.pps-nav-link[href], .pps-topbar .tb-links a[href]').forEach(function (link) {{
    if (link.getAttribute('href') !== path) return;
    link.classList.add('active');
    var group = link.closest('details.pps-nav-group');
    if (group) group.setAttribute('open', '');
  }});
  /* A calculator or a tool page lights up its hub in the nav. */
  var HUBS = {{
    '/calculators.html': {calc_paths},
    '/tools.html': {tool_paths}
  }};
  Object.keys(HUBS).forEach(function (hub) {{
    if (HUBS[hub].indexOf(path) === -1) return;
    document.querySelectorAll('.pps-sidebar a.pps-nav-link[href="' + hub + '"], .pps-topbar .tb-links a[href="' + hub + '"]').forEach(function (l) {{ l.classList.add('active'); }});
  }});
  if (bar.hasAttribute('data-below-hero')) {{
    var logo = null;
    var onScroll = function () {{
      if (!logo) logo = document.querySelector('.hero-logo');
      var past = logo ? logo.getBoundingClientRect().bottom <= bar.offsetHeight
                      : bar.getBoundingClientRect().top <= 0;
      if (past) bar.classList.add('stuck');
      else bar.classList.remove('stuck');
    }};
    window.addEventListener('scroll', onScroll, {{ passive: true }});
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', onScroll);
    else onScroll();
  }}
}})();
</script>
{TB_END}"""


CSS_LINKS = '<link rel="stylesheet" href="/styles/sidebar.css">\n<link rel="stylesheet" href="/styles/topbar.css">\n'


def sweep(path):
    s = open(path, encoding="utf-8").read()
    orig = s
    below = bool(re.search(r'<nav class="pps-topbar"[^>]*data-below-hero', s))
    # Old sidebars: some pages lack the start marker; anchor on the toggle button.
    sb = re.search(r'(?:' + re.escape(SB_START) + r'\s*)?<button class="pps-sidebar-toggle".*?' + re.escape(SB_END), s, re.S)
    tb = re.search(re.escape(TB_START) + r'.*?' + re.escape(TB_END), s, re.S)
    if tb:
        s = s[:tb.start()] + "\x00TB\x00" + s[tb.end():]
    if sb:
        sb = re.search(r'(?:' + re.escape(SB_START) + r'\s*)?<button class="pps-sidebar-toggle".*?' + re.escape(SB_END), s, re.S)
        s = s[:sb.start()] + "\x00SB\x00" + s[sb.end():]
    if not sb and not tb:
        m = re.search(r'<body[^>]*>\n?', s)
        s = s[:m.end()] + "\x00SB\x00\n\x00TB\x00\n" + s[m.end():]
    elif sb and not tb:
        s = s.replace("\x00SB\x00", "\x00SB\x00\n\x00TB\x00")
    elif tb and not sb:
        s = s.replace("\x00TB\x00", "\x00SB\x00\n\x00TB\x00")
    s = s.replace("\x00SB\x00", sidebar()).replace("\x00TB\x00", topbar(below))
    if "/styles/topbar.css" not in s:
        if "/styles/sidebar.css" in s:
            s = s.replace('<link rel="stylesheet" href="/styles/sidebar.css">\n', CSS_LINKS, 1)
        else:
            s = s.replace("</head>", CSS_LINKS + "</head>", 1)
    if s != orig:
        open(path, "w", encoding="utf-8").write(s)
        return True
    return False


if __name__ == "__main__":
    pages = [p for p in sorted(glob.glob("*.html")) if p not in SKIP]
    changed = [p for p in pages if sweep(p)]
    print(f"{len(changed)} of {len(pages)} pages rewritten")
