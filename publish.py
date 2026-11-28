"""Commit and push the files the daily run produces (tracking log, built pages, reports). Code changes are committed by hand, never here."""
import datetime as dt, os, subprocess
import pandas as pd
from config import ROOT

PATHS = ["tracking", "docs", "web/public/data.json", "reports/backtest.txt", "reports/backtest.json", "reports/niche_variable_tests.txt", "reports/niche.json", "reports/ablation.json", "reports/player_backtest.json"]
git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)

def main():
    git("add", "--", *[p for p in PATHS if (ROOT / p).exists()])
    if git("diff", "--cached", "--quiet").returncode == 0: return "publish: nothing new"
    secrets = [f.read_text().strip() for f in (ROOT / "data").glob("*.key") if f.read_text().strip()] + [os.environ[k] for k in ("ODDS_API_KEY", "APIFOOTBALL_KEY") if os.environ.get(k)]
    staged = git("diff", "--cached").stdout
    if any(k in staged for k in secrets):
        git("reset", "-q"); return "publish: ABORTED, the API key appears in the staged changes"
    n = len(pd.read_csv(ROOT / "tracking/predictions.csv"))
    c = git("commit", "-m", f"Daily update {dt.date.today():%Y-%m-%d}: {n} predictions logged")
    if c.returncode: return f"publish: commit failed: {c.stderr[-200:]}"
    if not git("remote").stdout.strip(): return "publish: committed locally (no remote)"
    r = git("pull", "--rebase", "--autostash")   # keep up with changes merged on GitHub (for example Dependabot) before pushing
    if r.returncode: git("rebase", "--abort"); return f"publish: committed locally; pull failed, push skipped: {r.stderr[-160:]}"
    p = git("push"); return "publish: pushed" if p.returncode == 0 else f"publish: push failed: {p.stderr[-200:]}"

if __name__ == "__main__":
    print(main())
