"""Tests for web routes that read from the osu! API (client replaced by a fake)."""
from types import SimpleNamespace

import pytest
from aiosu.models.beatmap import BeatmapDifficultyAttributes
from fastapi import FastAPI
from fastapi.testclient import TestClient

from autoref.core.auth import new_session
from autoref.core.mp_importer import ImportedGame, ImportedMatch, save_imported_match
from autoref.core.storage import MatchDatabase
from autoref.web.routes import mp_import, pool


class FakeOsuClient:
    """Stands in for aiosu.v2.Client: one finished game, played by user 1001."""

    def __init__(self):
        self.requested_match_ids = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        await self.aclose()

    async def aclose(self):
        pass

    async def get_multiplayer_match(self, match_id):
        self.requested_match_ids.append(match_id)
        score = SimpleNamespace(
            user_id=1001, score=800_000, accuracy=0.95, max_combo=500,
            passed=True, perfect=False, mods=[], rank=SimpleNamespace(value="A"),
        )
        game = SimpleNamespace(
            beatmap_id=5001, scores=[score], start_time="start", end_time="end", team_type="head-to-head",
        )
        return SimpleNamespace(
            match=SimpleNamespace(name="Test Match", start_time="start", end_time="end"),
            users=[SimpleNamespace(id=1001, username="NewName")],
            events=[SimpleNamespace(game=game)],
        )

    async def get_beatmap_attributes(self, beatmap_id, **kwargs):
        # The real aiosu model, so the route can only use fields that exist.
        return BeatmapDifficultyAttributes(max_combo=727, star_rating=6.789)


@pytest.fixture
def db(tmp_path):
    return MatchDatabase(tmp_path / "test.db")


@pytest.fixture
def osu(monkeypatch):
    fake = FakeOsuClient()
    monkeypatch.setattr("autoref.client.make_client", lambda: fake)
    return fake


@pytest.fixture
def client(db, osu):
    app = FastAPI()
    app.state.db = db
    server = SimpleNamespace(db=db)
    mp_import.register(app, server)
    pool.register(app, server)
    cursor = db._conn.execute(
        "INSERT INTO users(osu_user_id, osu_username, role, created_at) VALUES(1, 'host', 'host', 0)"
    )
    db._conn.commit()
    return TestClient(app, cookies={"session": new_session(cursor.lastrowid, db)})


def _import_match(db, games):
    return save_imported_match(db, ImportedMatch(
        match_id=123456, name="Test Match", games=games, users={1001: "OldName"},
        match_type="headtohead", start_time="start", end_time="end",
    ))


def _score():
    return {"user_id": 1001, "username": "OldName", "score": 800_000, "accuracy": 0.95,
            "max_combo": 500, "mods": [], "passed": True, "rank": "A"}


def test_refresh_reports_new_scores(client, db, osu):
    match_id = _import_match(db, games=[])
    r = client.get(f"/api/mp/refresh/{match_id}")
    assert r.status_code == 200
    assert osu.requested_match_ids == [123456]
    [game] = r.json()["new_games"]
    assert game["beatmap_id"] == 5001
    assert [s["user_id"] for s in game["scores"]] == [1001]


def test_refresh_reports_name_change_but_not_known_scores(client, db):
    match_id = _import_match(db, games=[
        ImportedGame(beatmap_id=5001, scores=[_score()], start_time="start", end_time="end"),
    ])
    r = client.get(f"/api/mp/refresh/{match_id}")
    assert r.status_code == 200
    assert r.json()["new_games"] == []
    assert r.json()["name_changes"] == [{"user_id": 1001, "old_name": "OldName", "new_name": "NewName"}]


def test_beatmap_attributes_with_mods(client):
    r = client.get("/api/beatmap/5001/attributes?mods=HDDT")
    assert r.status_code == 200
    assert r.json() == {"star_rating": 6.79, "max_combo": 727}
