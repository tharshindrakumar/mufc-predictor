"""All hand-maintained context lives here. Edit this file, not the code."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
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
    "Huddersfield": (53.654, -1.768), "Hull": (53.746, -0.368), "Ipswich": (52.055, 1.145),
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

# Palette per club for the web app, from the 2026/27 HOME KIT (not the badge). shirt = main shirt colour (the page hero), trim = the kit's secondary colour
# (sleeves, collar, stripes), acc = optional accent for cream sections. src = "stated" where 2026/27 kit coverage (SI, Football Kit Archive) names the colours,
# "assumed" where it does not and the club's traditional home colours are used. Hex values are my reading of those colour names: adjust to taste.
# Shorts/socks colours are not stated anywhere, so they are not used. No crests or logos.
FAVOURITE = TEAM
LEAGUE_COLORS = {"shirt": "#3F5568", "trim": "#F5F0E6"}   # neutral steel for the league-wide view
CLUB_COLORS = {
    "Arsenal": {"shirt": "#EF0107", "trim": "#FFFFFF", "src": "stated"},            # red and white, burgundy collar
    "Aston Villa": {"shirt": "#7B003C", "trim": "#95BFE5", "src": "stated"},         # sky blue collar (claret base is traditional)
    "Bournemouth": {"shirt": "#D71920", "trim": "#111111", "src": "stated"},         # wider black and red stripes
    "Brentford": {"shirt": "#E30613", "trim": "#FFFFFF", "src": "stated"},           # red and white stripes
    "Brighton": {"shirt": "#0057B8", "trim": "#FFFFFF", "src": "stated"},            # blue and white pinstripes
    "Chelsea": {"shirt": "#0047BB", "trim": "#E8B040", "src": "stated"},             # royal blue, gold accents
    "Coventry": {"shirt": "#1E3A8A", "trim": "#FFFFFF", "src": "stated"},            # deep blue, white stripes
    "Crystal Palace": {"shirt": "#FFFFFF", "trim": "#1B458F", "src": "stated"},      # white base, blue and red sash
    "Everton": {"shirt": "#003399", "trim": "#F4D03F", "src": "stated"},             # blue, white and yellow cuffs and collar
    "Fulham": {"shirt": "#FFFFFF", "trim": "#111111", "src": "stated"},              # white, black sleeve and cuff trim
    "Hull": {"shirt": "#F5A12D", "trim": "#111111", "src": "assumed"},               # stripes, colours not stated: traditional amber and black
    "Ipswich": {"shirt": "#0033A0", "trim": "#FFFFFF", "src": "assumed"},            # blue and white (only an emoji in a club post)
    "Leeds": {"shirt": "#FFFFFF", "trim": "#1D428A", "src": "assumed"},              # stripes, colours not stated: white, blue, yellow
    "Liverpool": {"shirt": "#A51C30", "trim": "#FFFFFF", "src": "stated"},           # "active maroon"
    "Man City": {"shirt": "#6CABDD", "trim": "#FFFFFF", "src": "stated"},            # sky blue fading to white
    "Man United": {"shirt": "#DA291C", "trim": "#FFFFFF", "src": "stated"},          # red, striped collar and cuffs (colour not stated)
    "Newcastle": {"shirt": "#111111", "trim": "#FFFFFF", "src": "stated"},           # black and white stripes
    "Nott'm Forest": {"shirt": "#D6001C", "trim": "#FFFFFF", "src": "assumed"},      # Garibaldi red base
    "Sunderland": {"shirt": "#EB172B", "trim": "#FFFFFF", "src": "stated"},          # red and white stripes
    "Tottenham": {"shirt": "#FFFFFF", "trim": "#1F4FB5", "src": "stated"}}           # white with Binary Blue
