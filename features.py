"""Build one row per match (played + upcoming) with only pre-match information. Output: data/features.csv"""
import datetime as dt, warnings
warnings.filterwarnings("ignore", category=__import__("pandas").errors.PerformanceWarning)
import numpy as np, pandas as pd
from scipy.optimize import brentq
from config import *

STATS = ["pts", "gf", "ga", "sh", "sot", "sha", "sota", "corn", "foul", "yel", "red", "cs",
         "xg", "xga", "fin", "dfn", "fh_gf", "fh_ga", "sh_gf", "sh_ga", "perf"]
WINDOWS = (3, 5, 10)
RAW = {"mid", "date", "season", "team", "opp", "home", "gf", "ga", "sh", "sot", "sha", "sota", "corn", "foul", "yel", "red",
       "pts", "cs", "gd", "elo", "opp_elo", "fh_gf", "fh_ga", "sh_gf", "sh_ga", "xg", "xga", "fin", "dfn", "perf"}

def load():
    m = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"])
    fx = pd.read_csv(DATA / "fixtures.csv", parse_dates=["Date"])
    fx = fx[fx.Date >= pd.Timestamp(dt.date.today())]
    fx = fx[~fx.set_index(["Date", "HomeTeam", "AwayTeam"]).index.isin(m.set_index(["Date", "HomeTeam", "AwayTeam"]).index)]
    extra = [pd.read_csv(p, parse_dates=["Date"]) for p in (DATA / "upcoming.csv", DATA / "odds_upcoming.csv") if p.exists()]   # CLI fixtures, Odds API odds
    if extra:  # same match in several files: keep the first non-null value per column (fixtures.csv carries odds)
        x = pd.concat([fx, *extra]); x = x[x.Date >= pd.Timestamp(dt.date.today())]
        fx = x[~x.set_index(["Date", "HomeTeam", "AwayTeam"]).index.isin(m.set_index(["Date", "HomeTeam", "AwayTeam"]).index)].groupby(["Date", "HomeTeam", "AwayTeam"], as_index=False).first()
    fx["Season"] = np.where(fx.Date.dt.month >= 7, fx.Date.dt.year, fx.Date.dt.year - 1)
    df = pd.concat([m, fx]).sort_values(["Date", "HomeTeam"], kind="stable").reset_index(drop=True)
    for c in df.columns.difference(["Date", "Time", "HomeTeam", "AwayTeam", "FTR", "Referee"]):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["played"] = df.FTHG.notna()
    return df

def add_elo(df):
    elo, seen, he, ae = {}, {}, [], []
    for r in df.itertuples():
        for t in (r.HomeTeam, r.AwayTeam):
            if t not in elo: elo[t] = 1450.0                       # promoted/new side
            elif seen[t] != r.Season: elo[t] = 1500 + 0.8 * (elo[t] - 1500)  # off-season regression
            seen[t] = r.Season
        h, a = elo[r.HomeTeam], elo[r.AwayTeam]; he.append(h); ae.append(a)
        if r.played:
            exp = 1 / (1 + 10 ** (-(h + 65 - a) / 400))
            s = 1.0 if r.FTHG > r.FTAG else 0.5 if r.FTHG == r.FTAG else 0.0
            gd = abs(r.FTHG - r.FTAG); k = 20 * (1 if gd <= 1 else 1.5 if gd == 2 else (11 + gd) / 8)
            elo[r.HomeTeam] += k * (s - exp); elo[r.AwayTeam] -= k * (s - exp)
    df["h_elo"], df["a_elo"] = he, ae
    return df, elo

def add_pi(df):
    """Pi-ratings (Constantinou & Fenton 2013): separate home/away goal-difference ratings."""
    R, out = {}, []
    for r in df.itertuples():
        h = R.setdefault(r.HomeTeam, [0.0, 0.0]); a = R.setdefault(r.AwayTeam, [0.0, 0.0])
        out.append((h[0], h[1], a[0], a[1]))
        if r.played:
            err = (r.FTHG - r.FTAG) - (h[0] - a[1])
            d = 0.035 * np.sign(err) * 3 * np.log10(1 + abs(err))
            h[0] += d; h[1] += 0.7 * d; a[1] -= d; a[0] -= 0.7 * d
    o = np.array(out)
    df["h_pi"], df["a_pi"] = o[:, 0], o[:, 3]
    df["d_pi"] = o[:, 0] - o[:, 3]
    df["d_pi_all"] = (o[:, 0] + o[:, 1]) / 2 - (o[:, 2] + o[:, 3]) / 2

def long_table(df):
    def side(h, a, home):
        g, o = ("FTHG", "FTAG") if home else ("FTAG", "FTHG")
        hg, hga = ("HTHG", "HTAG") if home else ("HTAG", "HTHG")
        sh, sa, sot, sota, co, fo, ye, re = (("HS", "AS", "HST", "AST", "HC", "HF", "HY", "HR") if home
                                             else ("AS", "HS", "AST", "HST", "AC", "AF", "AY", "AR"))
        return pd.DataFrame(dict(mid=df.index, date=df.Date, season=df.Season, team=df[h], opp=df[a], home=int(home),
                                 gf=df[g], ga=df[o], sh=df[sh], sot=df[sot], sha=df[sa], sota=df[sota],
                                 corn=df[co], foul=df[fo], yel=df[ye], red=df[re], fh_gf=df[hg], fh_ga=df[hga],
                                 elo=df["h_elo" if home else "a_elo"], opp_elo=df["a_elo" if home else "h_elo"]))
    L = pd.concat([side("HomeTeam", "AwayTeam", True), side("AwayTeam", "HomeTeam", False)])
    L = L.sort_values(["team", "date", "mid"]).reset_index(drop=True)
    nan = L.gf.isna()
    L["pts"] = np.where(nan, np.nan, np.where(L.gf > L.ga, 3, np.where(L.gf == L.ga, 1, 0)))
    L["cs"] = np.where(L.ga.isna(), np.nan, (L.ga == 0).astype(float))
    L["gd"] = L.gf - L.ga
    # shot-based xG proxy (free per-match xG is not available): ~30% of SoT, ~3% of other shots score
    L["xg"] = 0.30 * L.sot + 0.03 * (L.sh - L.sot); L["xga"] = 0.30 * L.sota + 0.03 * (L.sha - L.sota)
    L["fin"], L["dfn"] = L.gf - L.xg, L.xga - L.ga          # finishing / defensive over-performance (luck proxy)
    L["sh_gf"], L["sh_ga"] = L.gf - L.fh_gf, L.ga - L.fh_ga  # second-half goals (fitness / subs / mentality)
    s_exp = 1 / (1 + 10 ** (-(L.elo - L.opp_elo + np.where(L.home == 1, 65, -65)) / 400))
    L["perf"] = np.where(nan, np.nan, np.where(L.gf > L.ga, 1, np.where(L.gf == L.ga, .5, 0)) - s_exp)  # result vs Elo expectation
    return L

def team_features(L):
    prev = lambda g, c, w: g[c].transform(lambda s: s.shift(1).rolling(w, min_periods=1).mean())
    g = L.groupby("team")
    for c in STATS:
        for w in WINDOWS: L[f"{c}_{w}"] = prev(g, c, w)
    for c in ("pts", "gf", "ga", "perf"):                           # recency-weighted form
        L[f"{c}_ewm"] = g[c].transform(lambda s: s.shift(1).ewm(halflife=3, min_periods=1).mean())
    L["dom_5"] = L.sh_5 / (L.sh_5 + L.sha_5); L["acc_5"] = L.sot_5 / L.sh_5; L["conv_10"] = L.gf_10 / L.sh_10
    gv = L.groupby(["team", "home"])                                 # venue-specific form
    for c in ("pts", "gf", "ga"): L[f"v_{c}_5"] = prev(gv, c, 5)
    gh = L.groupby(["team", "opp"])                                  # head-to-head
    L["h2h_pts"], L["h2h_gd"] = prev(gh, "pts", 5), prev(gh, "gd", 5)
    L["h2h_n"] = gh.cumcount().clip(upper=10)
    L["rest"] = g.date.diff().dt.days.clip(upper=14)
    d = L.date.values.astype("datetime64[D]").astype(int)
    for days in (7, 14, 30):                                          # fixture congestion (league games only)
        cnt = np.zeros(len(L))
        for _, idx in g.indices.items():
            x = d[idx]; cnt[idx] = np.searchsorted(x, x, "left") - np.searchsorted(x, x - days, "left")
        L[f"games_{days}d"] = cnt
    gs = L.groupby(["team", "season"])
    L["ppg_season"] = gs.pts.transform(lambda s: s.shift(1).expanding().mean())
    L["md"] = gs.cumcount()
    return L

# ---------------------------------------------------------------- v2 context: managers, Europe-aware congestion, style, streaks (all pre-match facts)
PARK_THR = 0.10   # a side whose shots conceded exceed its shots taken by this share (last 10) is playing a low block

def add_managers(L):
    """Days under the current manager (latest Wikidata spell start on or before the match) and matches since he took over (0 = first match in charge)."""
    f = DATA / "managers.csv"; days, n = np.full(len(L), np.nan), np.full(len(L), np.nan)
    if f.exists():
        mg = pd.read_csv(f, parse_dates=["start"])
        for team, idx in L.groupby("team").indices.items():
            st = np.sort(mg[mg.team == team].start.values.astype("datetime64[D]"))
            if not len(st): continue
            d = L.date.values[idx].astype("datetime64[D]"); k = np.searchsorted(st, d, side="right") - 1; ok = k >= 0
            days[idx[ok]] = (d[ok] - st[k[ok]]).astype(int)
            n[idx[ok]] = pd.Series(np.where(ok, k, -1)).groupby(np.where(ok, k, -1)).cumcount().values[ok]
    L["mgr_days"], L["mgr_n"] = np.minimum(days, 3000), np.minimum(n, 200)
    return L

def add_europe(L):
    """All-competition congestion (league + Europe; domestic cups are not available), the European trip just made, and the European match coming up (a rotation signal)."""
    f = DATA / "europe.csv"; eu = pd.read_csv(f, parse_dates=["date"]) if f.exists() else pd.DataFrame(columns=["team", "date", "away"])
    cols = {c: np.zeros(len(L)) for c in ("games_7d_all", "games_14d_all", "eu_next4", "eu_last3", "eu_away_last3")}; rest = np.full(len(L), np.nan)
    for team, idx in L.groupby("team").indices.items():
        t = L.date.values[idx].astype("datetime64[D]"); e = eu[eu.team == team]; ed = np.sort(e.date.values.astype("datetime64[D]"))
        ea = np.sort(e[e.away == 1].date.values.astype("datetime64[D]")); allr = np.unique(np.concatenate([t, ed]))
        ss = np.searchsorted
        cols["games_7d_all"][idx] = ss(allr, t, "left") - ss(allr, t - 7, "left"); cols["games_14d_all"][idx] = ss(allr, t, "left") - ss(allr, t - 14, "left")
        cols["eu_next4"][idx] = ss(ed, t + 4, "right") - ss(ed, t, "right"); cols["eu_last3"][idx] = ss(ed, t, "left") - ss(ed, t - 3, "left"); cols["eu_away_last3"][idx] = ss(ea, t, "left") - ss(ea, t - 3, "left")
        p = ss(allr, t, "left") - 1; rest[idx] = np.where(p >= 0, (t - allr[np.maximum(p, 0)]).astype(float), np.nan)
    for c, v in cols.items(): L[c] = v
    L["rest_all"] = np.minimum(rest, 30); L["post_break"] = ((L.rest_all >= 12) & (L.md > 0)).astype(float)   # back from an international break
    return L

# Tactical tags: a team can carry several at once. Each is a pre-match label from its last 10 league matches, cut at league-wide percentiles
# (a fixed rule, so the thresholds hardly drift). Football-data has no possession or passing data, so these are shot/goal/card based proxies.
TAGS = {
    "deep_block": ("Deep block", lambda L, q: L.park_10 > q(L.park_10, .70)), "dominant": ("Dominates shots", lambda L, q: L.park_10 < q(L.park_10, .30)),
    "shot_heavy": ("Shoots a lot", lambda L, q: L.sh_10 >= q(L.sh_10, .67)), "clinical": ("Clinical finishing", lambda L, q: L.conv_10 >= q(L.conv_10, .67)),
    "counter": ("Counter-attacking", lambda L, q: (L.sh_10 <= q(L.sh_10, .40)) & (L.gf_10 >= q(L.gf_10, .50))),
    "physical": ("Physical and foul-heavy", lambda L, q: (L.foul_10 >= q(L.foul_10, .67)) & (L.yel_10 >= q(L.yel_10, .60))),
    "set_pieces": ("Corner and set-piece heavy", lambda L, q: L.corn_10 >= q(L.corn_10, .67)),
    "tight": ("Tight defence", lambda L, q: (L.sota_10 <= q(L.sota_10, .33)) & (L.ga_10 <= q(L.ga_10, .40))), "leaky": ("Leaky defence", lambda L, q: L.sota_10 >= q(L.sota_10, .67)),
    "open_games": ("Open, high-scoring games", lambda L, q: (L.gf_10 + L.ga_10) >= q(L.gf_10 + L.ga_10, .67)), "cagey": ("Cagey, low-scoring games", lambda L, q: (L.gf_10 + L.ga_10) <= q(L.gf_10 + L.ga_10, .33)),
    "fast_starter": ("Fast starters", lambda L, q: L.fh_gf_10 >= q(L.fh_gf_10, .67)), "late_finisher": ("Late finishers", lambda L, q: L.sh_gf_10 >= q(L.sh_gf_10, .67)),
    "card_prone": ("Card-prone", lambda L, q: L.yel_10 >= q(L.yel_10, .67)),
}

def add_tags(L):
    q = lambda s, p: s.quantile(p); ok = L.sh_10.notna() & L.sota_10.notna()
    for k, (_, rule) in TAGS.items(): L[f"tag_{k}"] = rule(L, q).astype(float).where(ok)
    opp = L[["mid", "team", *[f"tag_{k}" for k in TAGS]]].rename(columns={"team": "opp", **{f"tag_{k}": f"opp_tag_{k}" for k in TAGS}})
    L = L.merge(opp, on=["mid", "opp"], how="left").sort_values(["team", "date", "mid"]).reset_index(drop=True)
    for k in TAGS:   # how this team has done (v Elo expectation) against opponents carrying the tag, strictly before the match
        L[f"vs_tag_{k}"] = L.groupby("team").apply(lambda x, k=k: x.perf.where(x[f"opp_tag_{k}"] == 1).shift(1).expanding(min_periods=5).mean(), include_groups=False).reset_index(level=0, drop=True)
    return L

def add_referee_club(L, df):
    """How a club has done (v Elo expectation) under this referee before: the 'this ref always gives them nothing' idea. Blank for upcoming games until a referee is named."""
    L["ref"] = L.mid.map(df.Referee); g = L.groupby(["team", "ref"])
    L["ref_club_perf"] = g.perf.transform(lambda s: s.shift(1).expanding(min_periods=3).mean()); L["ref_club_n"] = g.cumcount().clip(upper=30)
    return L.drop(columns="ref")

def lab(hexcol):
    """sRGB hex -> CIE Lab, so colour distance matches what the eye sees."""
    c = np.array([int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]); c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    xyz = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]) @ c / np.array([.95047, 1, 1.08883]); f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])

def add_style(L):
    """Low-block opponents, the team's record against them, bogey teams, streaks, and revenge games."""
    L["park_10"] = (L.sha_10 - L.sh_10) / (L.sha_10 + L.sh_10)               # > 0: concedes more shots than it takes (sits deep)
    L = L.merge(L[["mid", "team", "park_10"]].rename(columns={"team": "opp", "park_10": "opp_park_10"}), on=["mid", "opp"], how="left").sort_values(["team", "date", "mid"]).reset_index(drop=True)
    g = L.groupby("team")
    vs_low = g.apply(lambda x: x.perf.where(x.opp_park_10 > PARK_THR).shift(1).expanding(min_periods=4).mean(), include_groups=False).reset_index(level=0, drop=True)
    vs_oth = g.apply(lambda x: x.perf.where(x.opp_park_10 <= PARK_THR).shift(1).expanding(min_periods=4).mean(), include_groups=False).reset_index(level=0, drop=True)
    L["vs_lowblock"], L["vs_other"] = vs_low, vs_oth; L["park_gap"] = vs_low - vs_oth   # negative = does worse than Elo expects against a low block
    gh = L.groupby(["team", "opp"])
    L["bogey"] = gh.perf.transform(lambda s: s.shift(1).expanding(min_periods=3).mean()); L["h2h_last_gd"] = gh.gd.shift(1)
    un, wl = np.zeros(len(L)), np.zeros(len(L))
    for _, idx in L.groupby("team").indices.items():
        ub = wn = 0
        for i in idx:
            un[i], wl[i] = ub, wn
            p = L.pts.values[i]
            if np.isnan(p): continue
            ub = ub + 1 if p >= 1 else 0     # unbeaten run
            wn = wn + 1 if p < 3 else 0      # winless run
    L["unbeaten"], L["winless"] = un, wl
    return L

def shin(o):
    """Shin (1993) de-vig: removes bookmaker margin assuming insider trading; handles favourite-longshot bias."""
    pi = 1 / np.asarray(o, float); b = pi.sum()
    f = lambda z: ((np.sqrt(z * z + 4 * (1 - z) * pi * pi / b) - z) / (2 * (1 - z))).sum() - 1
    try: z = brentq(f, 1e-9, 0.4)
    except ValueError: return pi / b
    p = (np.sqrt(z * z + 4 * (1 - z) * pi * pi / b) - z) / (2 * (1 - z))
    return p / p.sum()

def haversine(a, b):
    la1, lo1, la2, lo2 = map(np.radians, (*a, *b))
    return 6371 * 2 * np.arcsin(np.sqrt(np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2))

def add_market(df):
    sharp, soft = df[["PSH", "PSD", "PSA"]].values, df[["B365H", "B365D", "B365A"]].values
    use = np.where(np.isnan(sharp).any(1, keepdims=True), soft, sharp)   # Pinnacle (sharpest) else Bet365
    P = np.array([shin(r) if not np.isnan(r).any() else [np.nan] * 3 for r in use])
    df["p_h"], df["p_d"], df["p_a"] = P.T
    df["overround"] = (1 / use).sum(1)
    prop = (1 / soft) / (1 / soft).sum(1, keepdims=True)
    df["sharp_gap_h"] = prop[:, 0] - df.p_h                      # soft-book vs sharp-book disagreement
    df["odds_spread_h"], df["odds_spread_a"] = df.MaxH / df.AvgH - 1, df.MaxA / df.AvgA - 1   # bookmaker disagreement
    df["p_over25"] = (1 / df["B365>2.5"]) / (1 / df["B365>2.5"] + 1 / df["B365<2.5"])       # market's expected total goals
    df["ah"] = df.AHh                                            # Asian handicap line

def add_context(df):
    df["month"], df["dow"] = df.Date.dt.month, df.Date.dt.dayofweek
    df["hour"] = pd.to_numeric(df.Time.str.slice(0, 2), errors="coerce")
    df["xmas"] = (((df.month == 12) & (df.Date.dt.day >= 20)) | ((df.month == 1) & (df.Date.dt.day <= 2))).astype(int)
    w = np.zeros(len(df))  # distraction from big game launches: linear decay, weighted by release importance
    for date, _, wt in GAME_RELEASES:
        age = (df.Date - pd.Timestamp(date)).dt.days.values
        w = np.maximum(w, np.where((age >= 0) & (age <= GAME_WINDOW_DAYS), wt * (1 - age / GAME_WINDOW_DAYS), 0))
    df["game_w"] = w
    add_market(df)
    # fun calendar factors (tested in analysis.py only; the model never sees them)
    phase = ((df.Date.map(lambda d: d.to_julian_date()) - 2451550.1) / 29.530588853) % 1
    kit = {t: lab(c["shirt"]) for t, c in CLUB_COLORS.items()}   # today's home shirts, applied to every season: a rough fun variable
    df["kit_dist"] = [float(np.linalg.norm(kit[h] - kit[a])) if h in kit and a in kit else np.nan for h, a in zip(df.HomeTeam, df.AwayTeam)]
    df["kit_clash"] = (df.kit_dist < 25).astype(float).where(df.kit_dist.notna())
    alt = pd.read_csv(DATA / "altitude.csv").set_index("team").m if (DATA / "altitude.csv").exists() else pd.Series(dtype=float)
    df["alt_home"] = df.HomeTeam.map(alt); df["alt_diff"] = df.alt_home - df.AwayTeam.map(alt)   # metres above the visitors' own ground
    df["fullmoon"] = ((phase - 0.5).abs() < 0.07).astype(int); df["fri13"] = ((df.dow == 4) & (df.Date.dt.day == 13)).astype(int)
    lastsun = lambda y, m: (lambda d: d - pd.Timedelta(days=(d.weekday() + 1) % 7))(pd.Timestamp(y, m + 1, 1) - pd.Timedelta(days=1) if m < 12 else pd.Timestamp(y, 12, 31))
    changes = [lastsun(y, m) for y in range(2009, 2028) for m in (3, 10)]
    df["clock_change"] = df.Date.map(lambda d: int(any(c - pd.Timedelta(days=2) <= d <= c + pd.Timedelta(days=1) for c in changes)))
    km = [haversine(STADIUMS[h], STADIUMS[a]) if h in STADIUMS and a in STADIUMS else np.nan for h, a in zip(df.HomeTeam, df.AwayTeam)]
    df["travel_km"] = km; df["derby"] = (df.travel_km < 60).astype(int)
    df["_hw"] = np.where(df.played, (df.FTHG > df.FTAG).astype(float), np.nan)
    df["_cards"] = df.HY + df.AY + 2 * (df.HR + df.AR); df["_fouls"] = df.HF + df.AF
    gr = df.groupby("Referee")
    for c, n in (("_hw", "ref_homewin"), ("_cards", "ref_cards"), ("_fouls", "ref_fouls")):
        df[n] = gr[c].transform(lambda s: s.shift(1).expanding(min_periods=10).mean())
    wp = DATA / "weather.csv"
    if wp.exists():
        w, fp = pd.read_csv(wp, parse_dates=["Date"]), DATA / "weather_forecast.csv"
        if fp.exists(): w = pd.concat([w, pd.read_csv(fp, parse_dates=["Date"])]).drop_duplicates(["Date", "HomeTeam"])   # history first, forecast fills the future
        df = df.merge(w, on=["Date", "HomeTeam"], how="left")
    else: df[["temp", "rain", "wind"]] = np.nan
    mu = (df.HomeTeam == TEAM) | (df.AwayTeam == TEAM)
    df["mu"], df["mu_home"] = mu.astype(int), (df.HomeTeam == TEAM).astype(int)
    starts = pd.DataFrame(MU_MANAGERS, columns=["start", "mgr", "interim"]).assign(start=lambda x: pd.to_datetime(x.start))
    mg = pd.merge_asof(df[["Date"]].reset_index().sort_values("Date"), starts, left_on="Date", right_on="start").set_index("index")
    df["mu_mgr"] = mg.mgr.reindex(df.index).where(mu)
    df["mu_mgr_days"] = (df.Date - mg.start.reindex(df.index)).dt.days.where(mu)
    df["mu_interim"] = mg.interim.reindex(df.index).where(mu)
    return df

def build():
    df = load(); df, elo = add_elo(df); add_pi(df)
    L = team_features(long_table(df)); L = add_managers(L); L = add_europe(L); L = add_style(L); L = add_tags(L); L = add_referee_club(L, df)
    fcols = [c for c in L.columns if c not in RAW]
    for side, flag in (("h", 1), ("a", 0)):
        df = df.join(L[L.home == flag].set_index("mid")[fcols].add_prefix(f"{side}_"))
    new = {f"d_{c}": df[f"h_{c}"] - df[f"a_{c}"] for c in fcols}
    df = pd.concat([df, pd.DataFrame(new)], axis=1)
    df["d_elo"] = df.h_elo - df.a_elo
    df = add_context(df)
    df["y"] = np.select([df.FTHG > df.FTAG, df.FTHG == df.FTAG, df.FTHG < df.FTAG], [0, 1, 2], np.nan)
    df = df.drop(columns=[c for c in df if c.startswith("_")]).copy()
    df.to_csv(DATA / "features.csv", index=False)
    pd.Series(elo).sort_values(ascending=False).to_csv(DATA / "elo_now.csv", header=["elo"])
    return df

if __name__ == "__main__":
    d = build(); print(d.shape, "played", int(d.played.sum()), "upcoming", int((~d.played).sum()))
    print(d[d.played].filter(regex="^(p_|d_pi|d_xg_5|travel|derby|sharp|odds_spread|ah$)").describe().T[["count", "mean"]].round(3))
