"""Ground elevation for each club's stadium (metres) from Open-Meteo's free elevation API (no key) -> data/altitude.csv. Cached: grounds do not move."""
import pandas as pd, requests
from config import DATA, STADIUMS

def main():
    out = DATA / "altitude.csv"
    if out.exists(): return "altitude: cached"
    teams = list(STADIUMS); lat = ",".join(str(STADIUMS[t][0]) for t in teams); lon = ",".join(str(STADIUMS[t][1]) for t in teams)
    r = requests.get("https://api.open-meteo.com/v1/elevation", params=dict(latitude=lat, longitude=lon), timeout=30)
    if r.status_code != 200: return f"altitude: request failed ({r.status_code})"
    pd.DataFrame(dict(team=teams, m=r.json()["elevation"])).to_csv(out, index=False); return f"altitude: {len(teams)} grounds"

if __name__ == "__main__":
    print(main())
