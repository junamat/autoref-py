"""Tests for GET /api/stats/team_performances."""
from types import SimpleNamespace

import pandas as pd
from fastapi import FastAPI
from fastapi.testclient import TestClient

from autoref.web.routes.stats.team_performances import register


def _client(scores, team_stats):
    db = SimpleNamespace(
        get_all_scores=lambda **_filters: scores,
        get_team_stats=lambda: team_stats,
    )
    app = FastAPI()
    register(app, SimpleNamespace(db=db))
    return TestClient(app)


TEAM_STATS = pd.DataFrame({"team_name": ["Alpha", "Beta"], "matches_played": [2, 2], "wins": [0, 2]})


def test_teams_sorted_best_first():
    # Expected order differs from both the input order and the alphabetical one.
    scores = pd.DataFrame([
        {"team_name": team, "user_id": uid, "beatmap_id": bid, "score": score, "passed": True}
        for bid in (1, 2)
        for team, uid, score in [("Alpha", 10, 300_000), ("Beta", 20, 900_000), ("Gamma", 30, 600_000)]
    ])
    teams = _client(scores, TEAM_STATS).get("/api/stats/team_performances").json()["teams"]
    assert [t["team_name"] for t in teams] == ["Beta", "Gamma", "Alpha"]
    assert [t["avg_z"] for t in teams] == [1.0, 0.0, -1.0]


def test_no_scores_returns_records_only():
    teams = _client(pd.DataFrame(), TEAM_STATS).get("/api/stats/team_performances").json()["teams"]
    assert [(t["team_name"], t["win_rate"], t["avg_z"]) for t in teams] == [("Alpha", 0.0, None), ("Beta", 1.0, None)]
