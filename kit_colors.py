"""Read each club's current HOME kit colours from the kit parameters of its Wikipedia infobox (crowd-edited, but traceable).
Prints a review table; `python kit_colors.py --json` writes data/kit_colors.json. Wikipedia text is CC BY-SA: only colour hex values (facts) are used."""
import json, re, sys
import requests
from config import DATA

PAGES = {"Arsenal": "Arsenal F.C.", "Aston Villa": "Aston Villa F.C.", "Bournemouth": "AFC Bournemouth", "Brentford": "Brentford F.C.", "Brighton": "Brighton & Hove Albion F.C.",
         "Chelsea": "Chelsea F.C.", "Coventry": "Coventry City F.C.", "Crystal Palace": "Crystal Palace F.C.", "Everton": "Everton F.C.", "Fulham": "Fulham F.C.", "Hull": "Hull City A.F.C.",
         "Ipswich": "Ipswich Town F.C.", "Leeds": "Leeds United F.C.", "Liverpool": "Liverpool F.C.", "Man City": "Manchester City F.C.", "Man United": "Manchester United F.C.",
         "Newcastle": "Newcastle United F.C.", "Nott'm Forest": "Nottingham Forest F.C.", "Sunderland": "Sunderland A.F.C.", "Tottenham": "Tottenham Hotspur F.C."}
H = {"User-Agent": "match-quant/1.0 (personal non-commercial football project)"}

def kit(text):
    g = lambda k: (re.search(rf"\|\s*{k}\s*=\s*#?([0-9A-Fa-f]{{6}})\b", text) or [None, None])[1]
    pat = re.search(r"\|\s*pattern_b1\s*=\s*([^\n|]*)", text)
    return dict(body=g("body1"), left=g("leftarm1"), right=g("rightarm1"), shorts=g("shorts1"), socks=g("socks1"), pattern=(pat[1].strip() if pat else None))

def main():
    out = {}
    for club, page in PAGES.items():
        r = requests.get("https://en.wikipedia.org/w/index.php", params=dict(title=page, action="raw"), headers=H, timeout=30)
        out[club] = dict(page=page, **kit(r.text)) if r.status_code == 200 else dict(page=page, error=r.status_code)
    if "--json" in sys.argv: (DATA / "kit_colors.json").write_text(json.dumps(out, indent=1))
    return out

if __name__ == "__main__":
    for c, k in main().items(): print(f"{c:15} body={k.get('body')} left={k.get('left')} right={k.get('right')} shorts={k.get('shorts')} socks={k.get('socks')} pattern={k.get('pattern')} {k.get('error', '')}")
