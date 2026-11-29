#!/usr/bin/env python3
"""Per-player "vs the line he was given" files for the Prop Shop (NBA + NFL).

The pages' L5 / L10 windows grade a player's past games against TODAY's line.
This derives the other question: how did he do against the line the market
actually hung on him that night? One row per player-market-game with that
game's closing line, the vig-free close, and the result.

Sources (no new pulls; everything is already on disk or on our own feed):
  data/<sport>/prop_results.json          the nightly grader's ledger (live, this season)
  nba-ev history/nba/backfill/*.jsonl      NBA 2025-26 from SGO's finished-event closes
                                           (built once in nba-ev; static)

Writes:
  data/<sport>/lines/<id>.json            this season's tracked games for one player
  data/nba/lines/prev/<id>.json           last season (NBA only), written once, never churns
  data/<sport>/lines/summary.json         per player per market: n / over hits / pushes for
                                          this season, last 10 tracked, last season (the slate's
                                          "vs line" column reads this one file)

Row shape (compact): [g, opp, home, key, open, close, fairOver, result]
  g = ET date (NBA) or week number (NFL); open/fairOver may be null.
Files are compared byte-for-byte before writing, so an idle player causes no git churn.
Stdlib only.
"""
import gzip, io, json, os, re, sys, unicodedata, urllib.request
from collections import defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
NBA_BACKFILL = os.environ.get("NBA_BACKFILL", "https://nba-ev.vercel.app/history/nba/backfill/")
FULL = os.environ.get("PROP_LINES_FULL") == "1"        # rebuild last-season files even if present
FIELDS = ["g", "opp", "home", "key", "open", "close", "fair", "res"]

# SGO market -> page key (NBA). Others in the backfill (fieldGoalsMade, ...) are not on the pages.
NBA_KEY = {"points": "pts", "rebounds": "reb", "assists": "ast", "threePointersMade": "tpm",
           "points+rebounds+assists": "pra", "points+rebounds": "pr", "points+assists": "pa",
           "rebounds+assists": "ra", "steals": "stl", "blocks": "blk", "blocks+steals": "sb",
           "doubleDouble": "dd", "turnovers": "tov"}
SGO_TEAM = {"NYK": "NY", "SAS": "SA", "GSW": "GS", "NOP": "NO", "UTA": "UTAH", "UJA": "UTAH",
            "WAS": "WSH", "PHO": "PHX", "BRK": "BKN", "CHO": "CHA"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s); s = re.sub(r"[^a-z ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def fetch(url):
    if not url.startswith("http"):                      # NBA_BACKFILL may point at a local folder
        return open(url, encoding="utf-8").read()
    req = urllib.request.Request(url, headers={"User-Agent": "pps-propshop/1.0", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return raw.decode("utf-8")


def write_if_changed(path, obj):
    blob = json.dumps(obj, separators=(",", ":"))
    try:
        if open(path).read() == blob:
            return False
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(blob)
    return True


def live_rows(sport):
    """ledger rows -> {id: [row]} using the page key the grader already assigned"""
    try:
        led = json.load(open(os.path.join(DATA, sport, "prop_results.json")))
    except FileNotFoundError:
        return {}, None
    out = defaultdict(list)
    for r in led.get("rows", []):
        if r.get("result") is None or not r.get("key"):
            continue
        g = r["date"] if sport == "nba" else r["week"]
        opp = r["home"] if r["team"] == r["away"] else r["away"]
        out[r["id"]].append([g, opp, 1 if r["team"] == r["home"] else 0, r["key"],
                             r.get("open"), r["close"], r.get("fairOverClose"), r["result"]])
    return out, led


def nba_backfill_rows(players_index, this_season):
    """nba-ev backfill -> {espn id: [row]}. this_season=False: last season's rows (the
    static prev files). this_season=True: this season's rows, used only to fill games the
    live tracker missed (a late pull, a line posted after our last pre-tip pull).

    Names are matched on the full name alone when it is unique in the player DB (no two
    rostered NBA players share one today), so a player who changed teams keeps his
    history. Team is only the tiebreaker when a name is not unique."""
    by_name, by_name_team = defaultdict(list), defaultdict(list)
    for pid, name, team, pos, _ in players_index["players"]:
        n = norm(name); by_name[n].append(pid); by_name_team[n + "|" + team].append(pid)
    idx = json.loads(fetch(NBA_BACKFILL + "index.json"))
    files = sorted({v["file"] for v in idx["days"].values() if v.get("file")})
    season_cut = str(players_index["season"] - 1) + "-10-01"       # 2026-10-01: anything later is this season
    this_prefix = str(players_index["season"] - 1) + "-"            # "2026-" : this season's files (2026-27_...)
    out, matched, seen, n_rows = defaultdict(list), set(), set(), 0
    for fn in files:
        if fn.startswith(this_prefix) != this_season:
            continue
        for line in fetch(NBA_BACKFILL + fn).splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("result") is None or r.get("close") is None or (r["date"] >= season_cut) != this_season:
                continue
            key = NBA_KEY.get(r["market"])
            if not key:
                continue
            team = SGO_TEAM.get(r["team"], r["team"])
            n = norm(r["player"]); seen.add((r["player"], team))
            pids = by_name.get(n) or []
            if len(pids) > 1:
                pids = by_name_team.get(n + "|" + team) or []
            if len(pids) != 1:
                continue
            matched.add((r["player"], team))
            opp = SGO_TEAM.get(r["home"] if r["team"] == r["away"] else r["away"], r["home"] if r["team"] == r["away"] else r["away"])
            out[pids[0]].append([r["date"], opp, 1 if r["team"] == r["home"] else 0, key,
                                 r.get("open"), r["close"], r.get("closeFairOver"), r["result"]])
            n_rows += 1
    print("  nba backfill (%s): %d rows for %d players · names matched %d/%d (unmatched = not on a roster now)"
          % ("this season" if this_season else "last season", n_rows, len(out), len(matched), len(seen)))
    return out


def summarize(cur, prev):
    """{key: {cur:[n,over,push], l10:[n,over,push], prev:[n,over,push], margin:avg(result-close) over cur+prev}}"""
    out = {}
    keys = {r[3] for r in cur} | {r[3] for r in prev}
    for k in keys:
        c = sorted([r for r in cur if r[3] == k], key=lambda r: str(r[0]))
        p = sorted([r for r in prev if r[3] == k], key=lambda r: str(r[0]))
        tally = lambda rs: [len(rs), sum(1 for r in rs if r[7] > r[5]), sum(1 for r in rs if r[7] == r[5])]
        allrows = p + c
        l10 = allrows[-10:]
        margin = round(sum(r[7] - r[5] for r in allrows) / len(allrows), 2) if allrows else None
        out[k] = {"cur": tally(c), "l10": tally(l10), "prev": tally(p), "margin": margin}
    return out


def build(sport):
    print(sport.upper())
    cur, led = live_rows(sport)
    prev = {}
    if sport == "nba":
        players_index = json.load(open(os.path.join(DATA, "nba", "players.json")))
        prev_dir = os.path.join(DATA, "nba", "lines", "prev")
        have_prev = os.path.isdir(prev_dir) and len(os.listdir(prev_dir)) > 100
        if FULL or not have_prev:
            prev = nba_backfill_rows(players_index, False)
            n = 0
            for pid, rows in prev.items():
                rows.sort(key=lambda r: str(r[0]))
                n += write_if_changed(os.path.join(prev_dir, pid + ".json"), {"f": FIELDS, "season": players_index["prevSeasonLabel"], "rows": rows})
            print("  last season: %d player files written" % n)
        else:
            for fn in os.listdir(prev_dir):
                if fn.endswith(".json"):
                    prev[fn[:-5]] = json.load(open(os.path.join(prev_dir, fn)))["rows"]
            print("  last season: %d player files reused" % len(prev))
    if sport == "nba":
        # this season: the live tracker owns every game it saw before tip; the SGO backfill
        # fills the games it missed. Live rows win on overlap (same game date and market).
        filled = 0
        for pid, rows in nba_backfill_rows(players_index, True).items():
            have = {(r[0], r[3]) for r in cur.get(pid, [])}
            add = [r for r in rows if (r[0], r[3]) not in have]
            if add:
                cur[pid] = cur.get(pid, []) + add; filled += len(add)
        print("  this season: %d rows filled from the SGO backfill" % filled)
    live_dir = os.path.join(DATA, sport, "lines")
    os.makedirs(live_dir, exist_ok=True)
    changed, keep = 0, set()
    for pid, rows in cur.items():
        rows.sort(key=lambda r: str(r[0]))
        keep.add(pid + ".json")
        changed += write_if_changed(os.path.join(live_dir, pid + ".json"), {"f": FIELDS, "rows": rows})
    for fn in os.listdir(live_dir):                       # a player whose rows vanished (regrade) loses his file
        if fn.endswith(".json") and fn != "summary.json" and fn not in keep:
            os.remove(os.path.join(live_dir, fn))
    summary = {pid: summarize(cur.get(pid, []), prev.get(pid, [])) for pid in set(cur) | set(prev)}
    gen = (led or {}).get("generatedAt") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_if_changed(os.path.join(live_dir, "summary.json"),
                     {"generatedAt": gen, "fields": FIELDS, "players": summary})
    print("  this season: %d players with tracked games (%d files changed) · summary: %d players"
          % (len(cur), changed, len(summary)))


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["nba", "nfl"]):
        build(s)
