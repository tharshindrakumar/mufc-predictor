"""One command: refresh data, find the next games, predict the next league game, attach news.  python run.py
Schedule it, e.g. crontab: 0 8 * * * cd <this dir> && python3 run.py >> reports/run.log 2>&1"""
import re, subprocess, sys, datetime as dt
import pandas as pd
import fetch, nextgame
from config import *

def failures(blocks):
    """Steps that broke: the tracker, dashboard, season forecast or publish. Optional data sources ("skipped") do not count."""
    bad = re.compile(r"^\[?(tracker|dashboard|season forecast|publish)[^\]\n]*(failed|ABORTED)")
    return [b.splitlines()[0][:200] for b in blocks if bad.match(b) or "(logging failed:" in b]

def main():
    fetch.main()   # sys.argv carries --no-weather if you want it skipped
    nxt = nextgame.upcoming(6)
    print("\nUPCOMING (all competitions):\n" + nxt[["when", "comp", "HomeTeam", "AwayTeam"]].to_string(index=False))
    first = nxt.iloc[0]; league = nxt[nxt.comp == "Premier League"].iloc[0]
    opp = lambda r: r.AwayTeam if r.HomeTeam == TEAM else r.HomeTeam
    blocks = [f"# Briefing {dt.datetime.now():%Y-%m-%d %H:%M}\n",
              f"Next game: {first.HomeTeam} v {first.AwayTeam} ({first.comp}, {first.when:%a %d %b %H:%M} UTC)"]
    if first.comp != "Premier League":
        blocks.append(f"NOTE: next game is {first.comp}; the model is Premier League-only (no data/ratings for {opp(first)}). "
                      f"Predicting the next league game instead; MU will play it after a European game.")
    cmd = [sys.executable, "predict.py", "--opp", opp(league), "--venue", "home" if league.HomeTeam == TEAM else "away",
           "--date", f"{league.when:%Y-%m-%d}", "--kickoff", f"{league.when:%H:%M}", "--skip-backtest"]
    if "--backtest" in sys.argv: cmd.remove("--skip-backtest")
    pred = subprocess.run(cmd, capture_output=True, text=True)
    blocks.append(pred.stdout if pred.returncode == 0 else "PREDICT FAILED:\n" + pred.stderr[-1500:])
    # all-competition congestion (the league-only rest figure above ignores European games)
    dates = nextgame.all_dates(); ref = league.when.normalize()
    prior = dates[dates < ref]
    blocks.append(f"All-competition schedule load: last MU game {(ref - prior.max()).days}d before kickoff, "
                  f"{int((prior >= ref - pd.Timedelta(days=14)).sum())} games in prior 14d, "
                  f"{int(((dates > ref) & (dates <= ref + pd.Timedelta(days=4))).sum())} in next 4d")
    blocks += [nextgame.news_block("Manchester United", "Man United"), nextgame.news_block(opp(league), opp(league))]
    try:
        import altitude, europe, fpl_xg, managers, minutes, odds_api, player_backtest, time, track
        pbf = REPORTS / "player_backtest.json"   # the player-layer backtest is refreshed every few days
        fs = [managers.main, europe.main, altitude.main, minutes.main] + ([player_backtest.main] if not pbf.exists() or time.time() - pbf.stat().st_mtime > 3 * 86400 else [])
        for f in fs:
            try: blocks.append(f"[{f()}]")
            except Exception as ex: blocks.append(f"[{f.__module__} skipped: {type(ex).__name__}]")
        blocks.append(f"[{odds_api.main()}; fpl xg: {fpl_xg.main()} new matches]"); blocks.append(track.main())
    except Exception as ex: blocks.append(f"[tracker failed: {ex}]")   # never let the tracker break the briefing
    try:
        import dashboard, export_web, injuries, simtrack; injuries.main(); dashboard.main(); export_web.main(); blocks.append(f"[{simtrack.main()}]"); export_web.main()
    except Exception as ex: blocks.append(f"[dashboard failed: {ex}]")
    try:
        from diagnosis.season import forecast; blocks.append(f"[{forecast.main()}]")
    except Exception as ex: blocks.append(f"[season forecast failed: {ex}]")   # never let it break the briefing
    try:
        import publish; blocks.append(publish.main())
    except Exception as ex: blocks.append(f"[publish failed: {ex}]")
    text = "\n\n".join(blocks); print("\n" + text)
    (REPORTS / "latest.md").write_text(text)
    if failures(blocks): sys.exit("FAILED: " + " | ".join(failures(blocks)))   # after publishing, so good data still goes out but the cloud run goes red

if __name__ == "__main__":
    main()
