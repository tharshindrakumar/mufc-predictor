"""Download results+odds (football-data.co.uk), fixtures, and daily weather (Open-Meteo). Cached in data/."""
import io, sys, datetime as dt
import pandas as pd, requests
from config import *

COLS = ["Date", "Time", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "Referee", "HS", "AS",
        "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR", "B365H", "B365D", "B365A",
        "PSH", "PSD", "PSA", "AvgH", "AvgD", "AvgA", "MaxH", "MaxD", "MaxA", "B365>2.5", "B365<2.5", "AHh"]

def get_csv(url):
    r = requests.get(url, timeout=30)
    txt = r.content.decode("utf-8-sig", errors="replace")  # r.text mis-decodes the BOM
    if r.status_code != 200 or not txt.startswith("Div"):
        return None
    df = pd.read_csv(io.StringIO(txt), on_bad_lines="skip")
    df = df.dropna(subset=["HomeTeam", "AwayTeam", "Date"])
    for c in COLS:
        if c not in df: df[c] = pd.NA
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
    return df[COLS]

def seasons():
    y = dt.date.today().year + 1
    for s in range(FIRST_SEASON, y):
        yield s, f"{s % 100:02d}{(s + 1) % 100:02d}"

def main():
    frames = []
    for s, code in seasons():
        df = get_csv(f"https://www.football-data.co.uk/mmz4281/{code}/E0.csv")
        if df is None: continue
        df["Season"] = s; frames.append(df); print("season", code, len(df))
    m = pd.concat(frames).drop_duplicates(["Date", "HomeTeam", "AwayTeam"])
    m.to_csv(DATA / "matches.csv", index=False)
    fx = get_csv("https://www.football-data.co.uk/fixtures.csv")
    if fx is not None:
        fx = fx[fx.HomeTeam.notna()]
        fx.to_csv(DATA / "fixtures.csv", index=False); print("fixtures", len(fx))
    if "--no-weather" not in sys.argv: weather(m)

def weather(m):
    """Daily temp/rain/wind at each home stadium (one API call per ground)."""
    import time, os
    path = DATA / "weather.csv"
    old = pd.read_csv(path, parse_dates=["Date"]) if path.exists() else pd.DataFrame(columns=["Date", "HomeTeam"])
    out = [old] if len(old) else []
    start, end = m.Date.min().date(), min(m.Date.max().date() + dt.timedelta(days=14), dt.date.today())
    for team, (lat, lon) in STADIUMS.items():
        if team in set(old.HomeTeam) and old[old.HomeTeam == team].Date.max().date() >= end - dt.timedelta(days=7): continue
        for attempt in range(4):  # free API rate-limits: back off on 429
            time.sleep(3 + 30 * attempt)
            try:
                r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=60, params=dict(
                    latitude=lat, longitude=lon, start_date=start, end_date=end, timezone="Europe/London",
                    daily="temperature_2m_mean,precipitation_sum,wind_speed_10m_max"))
            except requests.RequestException: r = None   # timeouts happen (more so from cloud machines): skip this ground, the cache resumes next run
            if r is not None and r.status_code != 429: break
        if r is None or r.status_code != 200: print("weather fail", team, getattr(r, "status_code", "no reply")); continue
        try: d = r.json()["daily"]
        except (ValueError, KeyError): print("weather fail", team, "not JSON"); continue   # rate-limit pages are not JSON: skip this ground, resume next run
        out.append(pd.DataFrame({"Date": pd.to_datetime(d["time"]), "HomeTeam": team, "temp": d["temperature_2m_mean"],
                                 "rain": d["precipitation_sum"], "wind": d["wind_speed_10m_max"]}))
        pd.concat(out).drop_duplicates(["Date", "HomeTeam"]).to_csv(path, index=False)
    print("weather teams", pd.concat(out).HomeTeam.nunique())

def forecast(teams):
    """Open-Meteo 14-day forecast (no key) for the grounds of upcoming home sides -> data/weather_forecast.csv. Real history always wins in features."""
    import time
    rows = []
    for t in sorted(set(teams)):
        if t not in STADIUMS: continue
        lat, lon = STADIUMS[t]
        try: r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=30, params=dict(latitude=lat, longitude=lon, timezone="Europe/London", forecast_days=14,
                         daily="temperature_2m_mean,precipitation_sum,wind_speed_10m_max"))
        except requests.RequestException: continue
        if r.status_code != 200: continue
        d = r.json()["daily"]
        rows.append(pd.DataFrame({"Date": pd.to_datetime(d["time"]), "HomeTeam": t, "temp": d["temperature_2m_mean"], "rain": d["precipitation_sum"], "wind": d["wind_speed_10m_max"]})); time.sleep(1)
    if rows: pd.concat(rows).to_csv(DATA / "weather_forecast.csv", index=False)
    return len(rows)

if __name__ == "__main__":
    main()
