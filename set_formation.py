"""Record a team's formation and where it came from.
python set_formation.py "Man United" 4-2-3-1 --source last_match      (the shape used in their previous game)
python set_formation.py Brentford 3-5-2 --source predicted            (from a predicted-XI article)
python set_formation.py Brentford 4-3-3 --source confirmed            (the announced XI, about an hour before kickoff)"""
import argparse, datetime as dt, json, re
from config import ROOT

F = ROOT / "tracking" / "formations.json"
SOURCES = ("last_match", "predicted", "confirmed", "assumed")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("team"); ap.add_argument("shape"); ap.add_argument("--source", choices=SOURCES, required=True); ap.add_argument("--note", default="")
    a = ap.parse_args()
    if not re.fullmatch(r"\d(-\d){2,4}", a.shape) or sum(map(int, a.shape.split("-"))) != 10: raise SystemExit("shape must be outfield lines summing to 10, e.g. 4-2-3-1")
    d = json.loads(F.read_text()) if F.exists() else {}
    d[a.team] = dict(shape=a.shape, source=a.source, note=a.note, updated=f"{dt.date.today():%Y-%m-%d}")
    F.write_text(json.dumps(d, indent=1)); print("saved", a.team, a.shape, a.source)

if __name__ == "__main__":
    main()
