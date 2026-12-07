import copy
import json

import league


def fresh_league():
    return copy.deepcopy(league.load())


def test_cap_used():
    lg = fresh_league()
    assert league.cap_used(lg["teams"]["Your Team"]) == 37.5


def test_owns_player_and_pick():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    assert league.owns(your_team, "Marcus Doyle") is True
    assert league.owns(your_team, "Your Team 2027 1st") is True
    assert league.owns(your_team, "Not A Real Player") is False


def test_owns_is_scoped_per_team():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]
    assert league.owns(your_team, "Saskatoon 2027 1st") is False
    assert league.owns(saskatoon, "Saskatoon 2027 1st") is True


def test_validate_valid_trade():
    lg = fresh_league()
    errors = league.validate(lg, "Saskatoon", ["Marcus Doyle"], ["Zack Pelletier"])
    assert errors == []


def test_validate_insufficient_assets():
    lg = fresh_league()
    errors = league.validate(lg, "Saskatoon", ["Not A Real Player"], ["Zack Pelletier"])
    assert any("Not A Real Player" in e for e in errors)


def test_validate_cap_overflow():
    lg = fresh_league()
    errors = league.validate(
        lg, "Quebec", ["Danny Okafor"], ["Alexandre Fournier", "Marc-Andre Lemoyne"]
    )
    assert any("cap" in e.lower() for e in errors)


def test_validate_roster_too_small():
    lg = fresh_league()
    errors = league.validate(
        lg,
        "Saskatoon",
        ["Marcus Doyle", "Theo Brandt", "Sully Kowalski"],
        ["Saskatoon 2027 1st"],
    )
    assert any("roster" in e.lower() for e in errors)


def test_validate_roster_too_large():
    lg = fresh_league()
    errors = league.validate(
        lg,
        "Saskatoon",
        ["Your Team 2027 1st"],
        ["Dmitri Volkov", "Owen Beaulieu", "Zack Pelletier", "Soren Kallas", "Max Ferraro"],
    )
    assert any("roster" in e.lower() for e in errors)


def test_simulate_asset_movement():
    lg = fresh_league()
    new_lg = league.simulate(lg, "Saskatoon", ["Marcus Doyle"], ["Zack Pelletier"])

    your_team = new_lg["teams"]["Your Team"]
    saskatoon = new_lg["teams"]["Saskatoon"]

    your_names = [p["name"] for p in your_team["players"]]
    saskatoon_names = [p["name"] for p in saskatoon["players"]]

    assert "Marcus Doyle" not in your_names
    assert "Zack Pelletier" in your_names
    assert "Marcus Doyle" in saskatoon_names
    assert "Zack Pelletier" not in saskatoon_names

    moved = next(p for p in saskatoon["players"] if p["name"] == "Marcus Doyle")
    assert moved["cap_hit"] == 7.5


def test_simulate_no_mutation():
    lg = fresh_league()
    before = json.dumps(lg, sort_keys=True)
    league.simulate(lg, "Saskatoon", ["Marcus Doyle"], ["Zack Pelletier"])
    after = json.dumps(lg, sort_keys=True)
    assert before == after


def test_simulate_deep_copy():
    lg = fresh_league()
    new_lg = league.simulate(lg, "Saskatoon", ["Marcus Doyle"], ["Zack Pelletier"])

    moved = next(p for p in new_lg["teams"]["Saskatoon"]["players"] if p["name"] == "Marcus Doyle")
    moved["rating"] = 999

    original = next(p for p in lg["teams"]["Your Team"]["players"] if p["name"] == "Marcus Doyle")
    assert original["rating"] != 999


def test_reset_restores_seed(tmp_path, monkeypatch):
    seed = league.load()
    mutated = league.simulate(seed, "Saskatoon", ["Marcus Doyle"], ["Zack Pelletier"])
    league.save(mutated)

    restored = league.reset()
    assert restored == seed
    assert league.load() == seed
