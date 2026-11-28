"""Auto-detect Man Utd's upcoming games (all competitions) and pull fresh news headlines."""
import re, datetime as dt, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
import pandas as pd, requests
from config import *

_Y = pd.Timestamp.now().year if pd.Timestamp.now().month >= 7 else pd.Timestamp.now().year - 1   # season start year
FEEDS = {"Premier League": f"epl-{_Y}", "Champions League": f"champions-league-{_Y}", "Europa League": f"europa-league-{_Y}",
         "Conference League": f"conference-league-{_Y}", "FA Cup": f"fa-cup-{_Y}", "League Cup": f"league-cup-{_Y}"}  # unknown slugs just return nothing
RENAME = {"Man Utd": "Man United", "Spurs": "Tottenham", "Wolverhampton": "Wolves", "Nottingham Forest": "Nott'm Forest",
          "Newcastle United": "Newcastle", "Leeds United": "Leeds", "West Ham United": "West Ham", "Brighton & Hove Albion": "Brighton",
          "Coventry City": "Coventry", "Hull City": "Hull", "Ipswich Town": "Ipswich"}
HEADERS = {"User-Agent": "Mozilla/5.0 (personal football model)"}

def fixtures():
    rows = []
    for comp, slug in FEEDS.items():
        try:
            r = requests.get(f"https://fixturedownload.com/feed/json/{slug}/man-utd", timeout=20, headers=HEADERS)
            if r.status_code == 200: rows += [dict(e, comp=comp) for e in r.json()]
        except Exception as ex: print("fixture feed failed", comp, ex)
    d = pd.DataFrame(rows)
    d["when"] = pd.to_datetime(d.DateUtc.str.replace("Z", ""))
    for c in ("HomeTeam", "AwayTeam"): d[c] = d[c].replace(RENAME)
    return d.sort_values("when").reset_index(drop=True)

def played_dates():
    m = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"])
    return set(m[(m.HomeTeam == TEAM) | (m.AwayTeam == TEAM)].Date)

def upcoming(n=5):
    """Next fixtures. A league fixture whose date is already in matches.csv is treated as played (the feed lags)."""
    d = fixtures(); done = played_dates()
    d = d[(d.when >= pd.Timestamp.utcnow().tz_localize(None) - pd.Timedelta(hours=3)) & ~d.when.dt.normalize().isin(done)]
    return d.head(n)

def all_dates():
    return fixtures().when.dt.normalize()

KEYS = {"injury": r"injur|ruled out|sidelined|setback|fitness|knock|hamstring|doubt|out for", "suspension": r"suspend|ban\b|red card|sent off",
        "return": r"return|back in|available|recovered|boost", "manager": r"sack|resign|appoint|interim|press conference|pochettino",
        "transfer": r"transfer|sign|loan|bid|contract|deal"}

def news(team_query, days=4, limit=12):
    url = f"https://news.google.com/rss/search?q={requests.utils.quote(team_query)}+football+when:{days}d&hl=en-GB&gl=GB&ceid=GB:en"
    out = []
    try:
        root = ET.fromstring(requests.get(url, timeout=20, headers=HEADERS).content)
        for it in root.iter("item"):
            out.append(dict(title=it.findtext("title"), src=it.findtext("source") or "", when=parsedate_to_datetime(it.findtext("pubDate"))))
    except Exception as ex: print("news failed", team_query, ex)
    out.sort(key=lambda x: x["when"], reverse=True)
    for o in out: o["tags"] = [k for k, rx in KEYS.items() if re.search(rx, o["title"], re.I)]
    return out[:limit]

def news_block(team_query, label):
    items = news(team_query)
    cnt = {k: sum(k in o["tags"] for o in items) for k in KEYS}
    lines = [f"### News — {label} ({len(items)} headlines, last 4d) | flags: " + ", ".join(f"{k} {v}" for k, v in cnt.items() if v)]
    lines += [f"- [{','.join(o['tags'])}] {o['title']} ({o['when']:%d %b %H:%M})" if o["tags"] else f"- {o['title']} ({o['when']:%d %b %H:%M})" for o in items]
    return "\n".join(lines)

if __name__ == "__main__":
    print(upcoming(6)[["when", "comp", "HomeTeam", "AwayTeam"]].to_string())
