"""Upcoming-match odds from The Odds API. Free key (about 500 requests a month): sign up yourself, then put it in env ODDS_API_KEY or data/odds_api.key (gitignored).
Without a key this does nothing. Writes data/odds_upcoming.csv with Pinnacle odds when listed, else the average across bookmakers."""
import os
import pandas as pd, requests
from config import DATA

RENAME = {"Manchester United": "Man United", "Manchester City": "Man City", "Tottenham Hotspur": "Tottenham", "Wolverhampton Wanderers": "Wolves", "Brighton and Hove Albion": "Brighton",
          "Nottingham Forest": "Nott'm Forest", "Newcastle United": "Newcastle", "Leeds United": "Leeds", "West Ham United": "West Ham", "AFC Bournemouth": "Bournemouth",
          "Ipswich Town": "Ipswich", "Leicester City": "Leicester", "Norwich City": "Norwich", "West Bromwich Albion": "West Brom", "Luton Town": "Luton", "Coventry City": "Coventry",
          "Hull City": "Hull", "Cardiff City": "Cardiff", "Swansea City": "Swansea", "Stoke City": "Stoke", "Huddersfield Town": "Huddersfield", "Birmingham City": "Birmingham",
          "Blackburn Rovers": "Blackburn", "Bolton Wanderers": "Bolton", "Wigan Athletic": "Wigan", "Queens Park Rangers": "QPR"}

def parse(events):
    rows = []
    for ev in events:
        h, a = ev["home_team"], ev["away_team"]; per = {}
        for bk in ev.get("bookmakers", []):
            m = next((m for m in bk["markets"] if m["key"] == "h2h"), None)
            if m: o = {x["name"]: x["price"] for x in m["outcomes"]}; per[bk["key"]] = (o.get(h), o.get("Draw"), o.get(a))
        per = {k: v for k, v in per.items() if None not in v}
        if not per: continue
        o = per.get("pinnacle") or tuple(sum(v[i] for v in per.values()) / len(per) for i in range(3))
        rows.append(dict(Date=ev["commence_time"][:10], HomeTeam=RENAME.get(h, h), AwayTeam=RENAME.get(a, a), PSH=o[0], PSD=o[1], PSA=o[2]))
    return rows

def main():
    key = os.environ.get("ODDS_API_KEY") or ((DATA / "odds_api.key").read_text().strip() if (DATA / "odds_api.key").exists() else "")
    if not key: return "odds: no key set (optional)"
    try: r = requests.get("https://api.the-odds-api.com/v4/sports/soccer_epl/odds/", timeout=30, params=dict(regions="uk,eu", markets="h2h", oddsFormat="decimal", apiKey=key))
    except requests.RequestException: return "odds: network error"   # the exception text contains the URL, and so the key: never print it
    if r.status_code != 200: return f"odds: request failed ({r.status_code})"
    rows = parse(r.json()); pd.DataFrame(rows).to_csv(DATA / "odds_upcoming.csv", index=False); return f"odds: {len(rows)} fixtures"

if __name__ == "__main__":
    print(main())
