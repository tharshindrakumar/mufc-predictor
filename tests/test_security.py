"""Security regressions: untrusted names never shape paths, and the API key never leaks through an error message."""
import requests
import odds_api
from predict import safe_name

def test_safe_name_blocks_path_traversal():
    n = safe_name("2026-11-28_../../etc/passwd_v_Brent ford.md")
    assert "/" not in n and "\\" not in n and " " not in n

def test_odds_api_error_never_contains_the_key(monkeypatch):
    monkeypatch.setenv("ODDS_API_KEY", "SECRETKEY123")
    def boom(*a, **k): raise requests.ConnectionError("failed for url: https://x/?apiKey=SECRETKEY123")
    monkeypatch.setattr(requests, "get", boom)
    assert "SECRETKEY123" not in odds_api.main()
