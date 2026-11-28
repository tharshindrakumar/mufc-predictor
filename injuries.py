"""Daily availability snapshot from the public Fantasy Premier League feed.
It publishes only today's injuries, doubts and suspensions (no history), so each run saves a dated file: history starts accumulating from the first run."""
import datetime as dt, json
import requests
from config import ROOT
from nextgame import HEADERS, RENAME

OUT = ROOT / "tracking" / "injuries"

def main():
    d = requests.get("https://fantasy.premierleague.com/api/bootstrap-static/", timeout=40, headers=HEADERS).json()
    teams = {t["id"]: RENAME.get(t["name"], t["name"]) for t in d["teams"]}
    rows = [dict(team=teams[e["team"]], player=e["web_name"], status=e["status"], chance=e["chance_of_playing_next_round"], news=e["news"], minutes=e["minutes"], selected_pct=float(e["selected_by_percent"]))
            for e in d["elements"] if e["status"] in ("i", "d", "s")]      # injured, doubtful, suspended
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{dt.date.today():%Y-%m-%d}.json").write_text(json.dumps(rows, indent=0))
    return len(rows)

if __name__ == "__main__":
    print(main(), "flagged players saved")
