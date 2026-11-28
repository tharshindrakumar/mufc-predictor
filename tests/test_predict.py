"""predict.py must score the fixture it was asked for, not whichever unplayed row sorts last."""
import pandas as pd
import pytest
from predict import pick_fixture

def table():
    return pd.DataFrame(dict(Date=pd.to_datetime(["2026-11-28", "2026-12-13", "2026-11-20"]), HomeTeam=["Man United", "Leeds", "Arsenal"],
                             AwayTeam=["Brentford", "Fulham", "Chelsea"], played=[False, False, True]))

def test_picks_the_requested_fixture_even_when_later_fixtures_exist():
    assert pick_fixture(table(), "Man United", "Brentford", "2026-11-28").HomeTeam.iloc[0] == "Man United"

def test_unknown_or_played_fixture_is_an_error():
    with pytest.raises(SystemExit): pick_fixture(table(), "Arsenal", "Chelsea", "2026-11-20")
    with pytest.raises(SystemExit): pick_fixture(table(), "Man United", "Brentford", "2026-12-01")
