"""All hand-maintained context lives here. Edit this file, not the code."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
def utc_today():
    """Today in UTC: fixtures and the gameweek schedule are in UTC, so a laptop ahead of UTC must not drop a fixture that has not kicked off."""
    import pandas as pd; return pd.Timestamp(pd.Timestamp.now("UTC").date())

for _d in (DATA, REPORTS, ROOT / "tracking"): _d.mkdir(exist_ok=True)   # a fresh clone (the cloud job) has no data/ folder, since it is gitignored
TEAM = "Man United"  # football-data.co.uk spelling
FIRST_SEASON = 2010  # 2010/11

# --- Manager tenures at Man Utd: (start date, name, interim?) ---
# VERIFY the last three: taken from news search (Nov 2026), single-source for Pochettino.
MU_MANAGERS = [
    ("2000-01-01", "Ferguson", 0), ("2013-07-01", "Moyes", 0), ("2014-04-22", "Giggs", 1),
    ("2014-07-16", "Van Gaal", 0), ("2016-05-27", "Mourinho", 0), ("2018-12-19", "Solskjaer", 0),
    ("2021-11-21", "Carrick(i)", 1), ("2021-12-03", "Rangnick", 1), ("2022-06-01", "Ten Hag", 0),
    ("2024-10-28", "Van Nistelrooy", 1), ("2024-11-11", "Amorim", 0), ("2026-01-13", "Carrick(i)", 1),
    ("2026-05-22", "Carrick", 0), ("2026-11-13", "Pochettino", 0),
]

# --- Distraction events (niche hypothesis: young squad gaming more => worse performance) ---
# (release date, name, weight). Window = days after release in which effect is assumed.
GAME_RELEASES = [
    ("2013-09-17", "GTA V", 1.0), ("2018-10-26", "RDR2", 0.8), ("2026-11-19", "GTA VI", 1.0),
    ("2020-11-10", "PS5 launch", 0.6), ("2022-12-18", "World Cup final (neutral)", 0.0),
] + [(f"{y}-09-{d}", f"FIFA/EA FC {y}", 0.4) for y, d in
     {2010: 28, 2011: 27, 2012: 27, 2013: 24, 2014: 23, 2015: 29, 2016: 29, 2017: 29, 2018: 28,
      2019: 27, 2020: 9, 2021: 1, 2022: 30, 2023: 29, 2024: 27, 2025: 26, 2026: 25}.items()]
GAME_WINDOW_DAYS = 21

# --- Manual prior applied in predict.py (log-odds shift on MU win prob, per unit of gaming-window weight).
# 0 = no assumption. analysis.py tests whether the data supports any non-zero value.
GTA6_PRIOR_LOGIT = 0.0

# Stadium lat/lon for weather (home team's ground). Missing => weather NaN.
STADIUMS = {
    "Arsenal": (51.555, -0.109), "Aston Villa": (52.509, -1.885), "Birmingham": (52.476, -1.868),
    "Blackburn": (53.729, -2.489), "Blackpool": (53.805, -3.048), "Bolton": (53.581, -2.536),
    "Bournemouth": (50.735, -1.838), "Brentford": (51.491, -0.289), "Brighton": (50.862, -0.084),
    "Burnley": (53.789, -2.230), "Cardiff": (51.473, -3.203), "Chelsea": (51.482, -0.191),
    "Crystal Palace": (51.398, -0.086), "Everton": (53.439, -2.966), "Fulham": (51.475, -0.222),
    "Huddersfield": (53.654, -1.768), "Hull": (53.746, -0.368), "Coventry": (52.448, -1.496), "Ipswich": (52.055, 1.145),
    "Leeds": (53.778, -1.572), "Leicester": (52.620, -1.142), "Liverpool": (53.431, -2.961),
    "Luton": (51.884, -0.432), "Man City": (53.483, -2.200), "Man United": (53.463, -2.291),
    "Middlesbrough": (54.578, -1.217), "Newcastle": (54.976, -1.622), "Norwich": (52.622, 1.309),
    "Nott'm Forest": (52.940, -1.133), "QPR": (51.509, -0.232), "Reading": (51.422, -0.983),
    "Sheffield United": (53.370, -1.471), "Southampton": (50.906, -1.391), "Stoke": (52.988, -2.175),
    "Sunderland": (54.914, -1.388), "Swansea": (51.643, -3.935), "Tottenham": (51.604, -0.066),
    "Watford": (51.650, -0.402), "West Brom": (52.509, -1.964), "West Ham": (51.539, -0.017),
    "Wigan": (53.548, -2.654), "Wolves": (52.590, -2.130),
}

REPO_URL = "https://github.com/tharshindrakumar/mufc-predictor"   # set to your GitHub URL to show a source link on the dashboard

# Formations come from tracking/formations.json (written by set_formation.py). Clubs not listed fall back to this shape, labelled "assumed".
DEFAULT_FORMATION = "4-4-2"

# Palette per club for the web app, from the 2026/27 HOME KIT (not the badge). shirt = main shirt colour (the page hero), trim = the kit's secondary colour.
# Source: each club's Wikipedia infobox kit data (python kit_colors.py prints it; every club's home kit there is the 2026/27 one, crowd-edited, so approximate).
# src = "wikipedia" where the shirt hex comes from that data; "estimate" where it could not be used: a pure placeholder (ff0000 / 0000ff), a stripe colour the
# infobox does not store, or no data. "conflict" = Wikipedia and 2026/27 kit coverage disagree. Trim colours come from the infobox shorts/socks where plain, else from
# kit coverage naming them. No crests or logos.
FAVOURITE = TEAM
LEAGUE_COLORS = {"shirt": "#3F5568", "trim": "#F5F0E6"}   # neutral steel for the league-wide view
CLUB_COLORS = {
    "Arsenal": {"shirt": "#F00000", "trim": "#FFFFFF", "src": "wikipedia"},            # red body, white sleeves and shorts
    "Aston Villa": {"shirt": "#69091C", "trim": "#BBD5F2", "src": "wikipedia"},         # claret, sky blue shorts and socks
    "Bournemouth": {"shirt": "#D71920", "trim": "#000000", "src": "estimate"},          # infobox base is black; the red stripe is not stored
    "Brentford": {"shirt": "#E30613", "trim": "#FFFFFF", "src": "estimate"},            # infobox base is white; the red stripe is not stored
    "Brighton": {"shirt": "#1144DD", "trim": "#FFFFFF", "src": "wikipedia"},            # blue; white pinstripes per kit coverage
    "Chelsea": {"shirt": "#14349B", "trim": "#E8B040", "src": "wikipedia"},             # blue; gold accents per kit coverage
    "Coventry": {"shirt": "#1E3A8A", "trim": "#FFFFFF", "src": "conflict"},             # infobox says sky blue; coverage says deep blue with white stripes
    "Crystal Palace": {"shirt": "#FFFFFF", "trim": "#1B458F", "src": "wikipedia"},      # white; blue and red sash per kit coverage
    "Everton": {"shirt": "#003399", "trim": "#F4D03F", "src": "estimate"},              # infobox gives pure 0000ff (placeholder); yellow cuffs per coverage
    "Fulham": {"shirt": "#FFFFFF", "trim": "#000000", "src": "wikipedia"},              # white, black shorts
    "Hull": {"shirt": "#F5A12D", "trim": "#000000", "src": "estimate"},                 # infobox base black; stripe colour not stored (traditional amber)
    "Ipswich": {"shirt": "#0333A0", "trim": "#FFFFFF", "src": "wikipedia"},
    "Leeds": {"shirt": "#FFFFFF", "trim": "#1D428A", "src": "estimate"},                # no hex in the infobox
    "Liverpool": {"shirt": "#8F1E32", "trim": "#FFFFFF", "src": "wikipedia"},           # "active maroon"
    "Man City": {"shirt": "#98C6EB", "trim": "#1C214F", "src": "wikipedia"},            # sky blue, navy socks
    "Man United": {"shirt": "#DA291C", "trim": "#FFFFFF", "src": "estimate"},           # infobox gives pure ff0000 (placeholder); white shorts, black socks
    "Newcastle": {"shirt": "#FFFFFF", "trim": "#000000", "src": "wikipedia"},           # white base, black shorts (black and white stripes)
    "Nott'm Forest": {"shirt": "#D70926", "trim": "#FFFFFF", "src": "wikipedia"},
    "Sunderland": {"shirt": "#EB172B", "trim": "#FFFFFF", "src": "estimate"},           # infobox gives pure ff0000 (placeholder); white stripes
    "Tottenham": {"shirt": "#FFFFFF", "trim": "#1F4FB5", "src": "estimate"}}            # white; Binary Blue trim has no infobox hex
