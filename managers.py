"""Manager spells for every club in the results file, from Wikidata head-coach statements (start/end dates, interims included where Wikidata has them).
Cached in data/managers.csv and refreshed every few days. Coverage is crowd-sourced: a spell Wikidata lacks simply extends the previous manager's tenure."""
import time
import pandas as pd, requests
from config import DATA

H = {"User-Agent": "match-quant/1.0 (personal non-commercial football project)"}
TITLES = {"Man United": "Manchester United F.C.", "Man City": "Manchester City F.C.", "Tottenham": "Tottenham Hotspur F.C.", "Wolves": "Wolverhampton Wanderers F.C.",
          "Newcastle": "Newcastle United F.C.", "Nott'm Forest": "Nottingham Forest F.C.", "West Brom": "West Bromwich Albion F.C.", "West Ham": "West Ham United F.C.",
          "QPR": "Queens Park Rangers F.C.", "Bournemouth": "AFC Bournemouth", "Brighton": "Brighton & Hove Albion F.C.", "Hull": "Hull City A.F.C.", "Sunderland": "Sunderland A.F.C.",
          "Swansea": "Swansea City A.F.C.", "Huddersfield": "Huddersfield Town A.F.C.", "Wigan": "Wigan Athletic F.C.", "Bolton": "Bolton Wanderers F.C.", "Leeds": "Leeds United F.C.",
          "Ipswich": "Ipswich Town F.C.", "Luton": "Luton Town F.C.", "Norwich": "Norwich City F.C.", "Leicester": "Leicester City F.C.", "Stoke": "Stoke City F.C.", "Cardiff": "Cardiff City F.C.",
          "Coventry": "Coventry City F.C.", "Birmingham": "Birmingham City F.C.", "Blackburn": "Blackburn Rovers F.C.", "Sheffield United": "Sheffield United F.C.", "Middlesbrough": "Middlesbrough F.C.",
          "Burnley": "Burnley F.C.", "Watford": "Watford F.C.", "Reading": "Reading F.C.", "Southampton": "Southampton F.C.", "Blackpool": "Blackpool F.C."}

def get_json(url, params, tries=5):
    for i in range(tries):
        r = requests.get(url, params=params, headers=H, timeout=60)
        if r.status_code == 200 and r.text.lstrip().startswith(("{", "[")): return r.json()
        time.sleep(min(float(r.headers.get("Retry-After", 0) or 0), 60) or 4 * (i + 1))   # rate limited or an HTML error page: honour Retry-After, else back off
    raise RuntimeError(f"no JSON from {url} (last status {r.status_code})")

def qids(teams):
    """Wikidata item for each club, resolved from its Wikipedia page title in batches of 40 (one request per batch)."""
    want = {t: TITLES.get(t, t + " F.C.") for t in teams}; out = {}
    for i in range(0, len(want), 40):
        chunk = dict(list(want.items())[i:i + 40])
        q = get_json("https://en.wikipedia.org/w/api.php", dict(action="query", prop="pageprops", ppprop="wikibase_item", titles="|".join(chunk.values()), redirects=1, format="json"))["query"]
        hop = {x["from"]: x["to"] for x in q.get("normalized", [])}; hop.update({x["from"]: x["to"] for x in q.get("redirects", [])})
        final = {p["title"]: p.get("pageprops", {}).get("wikibase_item") for p in q["pages"].values()}
        for team, title in chunk.items():
            t = title
            for _ in range(2): t = hop.get(t, t)
            if final.get(t): out[final[t]] = team
        time.sleep(1)
    return out

def parse(bindings, by_qid):
    rows = []
    for b in bindings:
        if "start" not in b: continue
        rows.append(dict(team=by_qid[b["club"]["value"].rsplit("/", 1)[1]], manager=b["mgrLabel"]["value"], start=b["start"]["value"][:10], end=b.get("end", {}).get("value", "")[:10]))
    return rows

def main(force=False):
    out = DATA / "managers.csv"
    if out.exists() and not force and time.time() - out.stat().st_mtime < 3 * 86400: return "managers: cached"
    m = pd.read_csv(DATA / "matches.csv"); teams = sorted(set(m.HomeTeam) | set(m.AwayTeam)); by_qid = qids(teams)
    values = " ".join(f"wd:{q}" for q in by_qid)
    sparql = f"""SELECT ?club ?mgrLabel ?start ?end WHERE {{ VALUES ?club {{ {values} }} ?club p:P286 ?s . ?s ps:P286 ?mgr . OPTIONAL {{ ?s pq:P580 ?start }} OPTIONAL {{ ?s pq:P582 ?end }}
                 SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
    try: res = get_json("https://query.wikidata.org/sparql", {"query": sparql, "format": "json"})
    except RuntimeError as ex: return f"managers: {ex}; keeping the cached file"
    d = pd.DataFrame(parse(res["results"]["bindings"], by_qid)).drop_duplicates().sort_values(["team", "start"])
    d.to_csv(out, index=False); return f"managers: {len(d)} spells for {d.team.nunique()} clubs"

if __name__ == "__main__":
    print(main(force=True))
