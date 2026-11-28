"""Daily availability snapshot from the public Fantasy Premier League feed: injured, doubtful, suspended, and players one booking away from a suspension.
The feed publishes only today's picture, so each run saves a dated file and history accumulates from the first run."""
import datetime as dt, json
import requests
from config import ROOT
from nextgame import HEADERS, RENAME

OUT = ROOT / "tracking" / "injuries"

def ban_target(gw):
    """Yellow cards that trigger a one-match-or-longer ban: 5 by matchday 19, 10 by 32, 15 by 37 (as I understand the Premier League rule: check the handbook).
    Returns None once the last threshold has passed."""
    return 5 if gw <= 19 else 10 if gw <= 32 else 15 if gw <= 37 else None

def at_risk(yellows, minutes, status, gw):
    t = ban_target(gw)
    return t is not None and yellows == t - 1 and minutes >= 300 and status in ("a", "d")

def main():
    d = requests.get("https://fantasy.premierleague.com/api/bootstrap-static/", timeout=40, headers=HEADERS).json()
    teams = {t["id"]: RENAME.get(t["name"], t["name"]) for t in d["teams"]}
    nxt = next((e["id"] for e in d["events"] if e["is_next"]), next((e["id"] for e in d["events"] if e["is_current"]), 38))
    rows = []
    for e in d["elements"]:
        risk = at_risk(e["yellow_cards"], e["minutes"], e["status"], nxt)
        if e["status"] in ("i", "d", "s") or risk:
            rows.append(dict(team=teams[e["team"]], player=e["web_name"], status=e["status"], chance=e["chance_of_playing_next_round"], news=e["news"], minutes=e["minutes"],
                             selected_pct=float(e["selected_by_percent"]), yellows=e["yellow_cards"], risk=bool(risk), ban_at=ban_target(nxt), next_gw=nxt))
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{dt.date.today():%Y-%m-%d}.json").write_text(json.dumps(rows, indent=0))
    return len(rows)

if __name__ == "__main__":
    print(main(), "flagged players saved")
