import copy
import json

import league

MIN_ROSTER = league.MIN_ROSTER
MAX_ROSTER = league.MAX_ROSTER


def fresh_league():
    return copy.deepcopy(league.load())


def avg(values):
    return sum(values) / len(values)


POTENTIAL_GROWTH_BANDS = [
    (18, 19, 8, 20),
    (20, 21, 5, 15),
    (22, 23, 3, 10),
    (24, 25, 1, 6),
    (26, 27, 0, 3),
    (28, 29, 0, 1),
]


def growth_band(age):
    for lo, hi, g_lo, g_hi in POTENTIAL_GROWTH_BANDS:
        if lo <= age <= hi:
            return g_lo, g_hi
    raise ValueError(f"no growth band for age {age}")


def test_cap_used():
    lg = fresh_league()
    team = lg["teams"]["Your Team"]
    expected = round(sum(p["cap_hit"] for p in team["players"]), 2)
    assert league.cap_used(team) == expected


def test_owns_player_and_pick():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    real_player = your_team["players"][0]["name"]
    assert league.owns(your_team, real_player) is True
    assert league.owns(your_team, "Your Team 2027 1st") is True
    assert league.owns(your_team, "Not A Real Player") is False


def test_owns_is_scoped_per_team():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]
    assert league.owns(your_team, "Saskatoon 2027 1st") is False
    assert league.owns(saskatoon, "Saskatoon 2027 1st") is True


def test_validate_valid_trade():
    # Give away Your Team's priciest player (frees cap room) for Saskatoon's
    # cheapest (Saskatoon has plenty of cap space to take on anything in return).
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]
    give_player = max(your_team["players"], key=lambda p: p["cap_hit"])["name"]
    receive_player = min(saskatoon["players"], key=lambda p: p["cap_hit"])["name"]

    errors = league.validate(lg, "Saskatoon", [give_player], [receive_player])
    assert errors == []


def test_validate_insufficient_assets():
    lg = fresh_league()
    saskatoon = lg["teams"]["Saskatoon"]
    receive_player = min(saskatoon["players"], key=lambda p: p["cap_hit"])["name"]

    errors = league.validate(lg, "Saskatoon", ["Not A Real Player"], [receive_player])
    assert any("Not A Real Player" in e for e in errors)


def test_validate_cap_overflow():
    # Your Team gives up its cheapest player (minimal relief) for Quebec's two
    # priciest (Quebec is a near-cap contender, so this should always overflow).
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    quebec = lg["teams"]["Quebec"]
    give_player = min(your_team["players"], key=lambda p: p["cap_hit"])["name"]
    top_two = sorted(quebec["players"], key=lambda p: -p["cap_hit"])[:2]
    receive_players = [p["name"] for p in top_two]

    errors = league.validate(lg, "Quebec", [give_player], receive_players)
    assert any("cap" in e.lower() for e in errors)


def test_validate_roster_too_small():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]
    give_players = [p["name"] for p in sorted(your_team["players"], key=lambda p: p["cap_hit"])[:3]]
    receive_pick = saskatoon["picks"][0]

    errors = league.validate(lg, "Saskatoon", give_players, [receive_pick])
    assert any("roster" in e.lower() for e in errors)


def test_validate_roster_too_large():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]
    give_pick = your_team["picks"][0]
    receive_players = [p["name"] for p in saskatoon["players"][:5]]

    errors = league.validate(lg, "Saskatoon", [give_pick], receive_players)
    assert any("roster" in e.lower() for e in errors)


def test_simulate_asset_movement():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]
    give_player = your_team["players"][0]
    receive_player = saskatoon["players"][0]

    new_lg = league.simulate(lg, "Saskatoon", [give_player["name"]], [receive_player["name"]])

    new_your_names = [p["name"] for p in new_lg["teams"]["Your Team"]["players"]]
    new_sask_names = [p["name"] for p in new_lg["teams"]["Saskatoon"]["players"]]

    assert give_player["name"] not in new_your_names
    assert receive_player["name"] in new_your_names
    assert give_player["name"] in new_sask_names
    assert receive_player["name"] not in new_sask_names

    moved = next(p for p in new_lg["teams"]["Saskatoon"]["players"] if p["name"] == give_player["name"])
    assert moved["cap_hit"] == give_player["cap_hit"]


def test_simulate_no_mutation():
    lg = fresh_league()
    give_name = lg["teams"]["Your Team"]["players"][0]["name"]
    receive_name = lg["teams"]["Saskatoon"]["players"][0]["name"]

    before = json.dumps(lg, sort_keys=True)
    league.simulate(lg, "Saskatoon", [give_name], [receive_name])
    after = json.dumps(lg, sort_keys=True)
    assert before == after


def test_simulate_deep_copy():
    lg = fresh_league()
    give_name = lg["teams"]["Your Team"]["players"][0]["name"]
    receive_name = lg["teams"]["Saskatoon"]["players"][0]["name"]

    new_lg = league.simulate(lg, "Saskatoon", [give_name], [receive_name])

    moved = next(p for p in new_lg["teams"]["Saskatoon"]["players"] if p["name"] == give_name)
    moved["rating"] = 999

    original = next(p for p in lg["teams"]["Your Team"]["players"] if p["name"] == give_name)
    assert original["rating"] != 999


def test_reset_restores_seed():
    seed = league.load()
    give_name = seed["teams"]["Your Team"]["players"][0]["name"]
    receive_name = seed["teams"]["Saskatoon"]["players"][0]["name"]

    mutated = league.simulate(seed, "Saskatoon", [give_name], [receive_name])
    league.save(mutated)

    restored = league.reset()
    assert restored == seed
    assert league.load() == seed


def test_every_team_starts_valid():
    lg = fresh_league()
    for name, team in lg["teams"].items():
        assert len(team["players"]) == 8, name
        cap_used = league.cap_used(team)
        assert cap_used <= lg["cap"] + 1e-9, name

        pos_counts = {}
        for p in team["players"]:
            pos_counts[p["pos"]] = pos_counts.get(p["pos"], 0) + 1
        assert pos_counts.get("G", 0) >= 1, name
        assert 2 <= pos_counts.get("D", 0) <= 3, name


def test_player_names_unique_across_league():
    lg = fresh_league()
    all_names = [p["name"] for team in lg["teams"].values() for p in team["players"]]
    assert len(all_names) == len(set(all_names))


def test_every_team_has_28_picks():
    lg = fresh_league()
    for name, team in lg["teams"].items():
        assert len(team["picks"]) == 28, name


def test_potential_rule_holds_for_every_player():
    # potential >= 97 is a deliberate "generational prospect" exception (3-5
    # league-wide) that's allowed to exceed its age band's normal growth ceiling.
    lg = fresh_league()
    for team in lg["teams"].values():
        for p in team["players"]:
            if p["age"] >= 30:
                assert p["potential"] == p["rating"], p["name"]
            else:
                g_lo, g_hi = growth_band(p["age"])
                assert p["rating"] + g_lo <= p["potential"], p["name"]
                if p["potential"] < 97:
                    assert p["potential"] <= min(99, p["rating"] + g_hi), p["name"]


def test_every_player_age_in_range():
    lg = fresh_league()
    for team in lg["teams"].values():
        for p in team["players"]:
            assert 18 <= p["age"] <= 45, p["name"]


def test_no_team_has_more_than_one_teen():
    lg = fresh_league()
    for name, team in lg["teams"].items():
        teens = [p for p in team["players"] if p["age"] <= 19]
        assert len(teens) <= 1, name


def test_at_most_four_veterans_leaguewide():
    lg = fresh_league()
    count = sum(1 for team in lg["teams"].values() for p in team["players"] if p["age"] >= 40)
    assert count <= 4


def test_entry_level_cap_hit_bounded():
    lg = fresh_league()
    for team in lg["teams"].values():
        for p in team["players"]:
            if p["age"] <= 21:
                assert p["cap_hit"] <= 2.5, p["name"]


def test_all_ratings_in_range():
    lg = fresh_league()
    for team in lg["teams"].values():
        for p in team["players"]:
            assert 60 <= p["rating"] <= 99, p["name"]


def test_exactly_one_player_rated_99():
    lg = fresh_league()
    count = sum(1 for t in lg["teams"].values() for p in t["players"] if p["rating"] == 99)
    assert count == 1


def test_no_goalie_above_93():
    lg = fresh_league()
    for team in lg["teams"].values():
        for p in team["players"]:
            if p["pos"] == "G":
                assert p["rating"] <= 93, p["name"]


def test_no_defenseman_above_95():
    lg = fresh_league()
    for team in lg["teams"].values():
        for p in team["players"]:
            if p["pos"] == "D":
                assert p["rating"] <= 95, p["name"]


def test_each_team_has_at_most_one_95_plus():
    lg = fresh_league()
    for name, team in lg["teams"].items():
        count = sum(1 for p in team["players"] if p["rating"] >= 95)
        assert count <= 1, name


def test_each_team_has_at_least_one_85_plus():
    # No team is hand-made anymore, so this now applies to all 32, including
    # "Your Team", Saskatoon, Quebec, and Hartford.
    lg = fresh_league()
    for name, team in lg["teams"].items():
        assert max(p["rating"] for p in team["players"]) >= 85, name


def test_rating_distribution_shape():
    lg = fresh_league()
    ratings = [p["rating"] for t in lg["teams"].values() for p in t["players"]]
    buckets = {
        "60-69": sum(1 for r in ratings if 60 <= r <= 69),
        "70-77": sum(1 for r in ratings if 70 <= r <= 77),
        "78-84": sum(1 for r in ratings if 78 <= r <= 84),
        "85-89": sum(1 for r in ratings if 85 <= r <= 89),
        "90-94": sum(1 for r in ratings if 90 <= r <= 94),
        "95-97": sum(1 for r in ratings if 95 <= r <= 97),
    }
    assert buckets["78-84"] == max(buckets.values())
    assert 4 <= buckets["95-97"] <= 6


def test_potential_97_plus_quota():
    lg = fresh_league()
    count = sum(1 for t in lg["teams"].values() for p in t["players"] if p["potential"] >= 97)
    assert 3 <= count <= 5


def test_your_team_composition_and_cap():
    lg = fresh_league()
    your_team = lg["teams"]["Your Team"]
    players = your_team["players"]

    assert "gm_persona" not in your_team

    cap_used = round(sum(p["cap_hit"] for p in players), 2)
    assert lg["cap"] - 3.5 <= cap_used <= lg["cap"] - 1.5, cap_used

    assert sum(1 for p in players if p["age"] >= 32) >= 2, "missing aging vets"
    assert sum(1 for p in players if p["age"] <= 25 and p["rating"] >= 80) >= 2, "missing good young players"


def test_saskatoon_is_youngest_and_owns_best_prospect():
    lg = fresh_league()
    teams = lg["teams"]

    ages = {name: avg([p["age"] for p in t["players"]]) for name, t in teams.items()}
    assert min(ages, key=ages.get) == "Saskatoon"

    best = max(
        ((name, p) for name, t in teams.items() for p in t["players"] if 18 <= p["age"] <= 20),
        key=lambda np: np[1]["rating"],
        default=(None, None),
    )
    assert best[0] == "Saskatoon"


def test_quebec_is_top_roster_near_cap_with_elite():
    lg = fresh_league()
    teams = lg["teams"]

    ratings = {name: avg([p["rating"] for p in t["players"]]) for name, t in teams.items()}
    ranked = sorted(teams, key=lambda name: -ratings[name])
    assert "Quebec" in ranked[:3]

    cap_used = round(sum(p["cap_hit"] for p in teams["Quebec"]["players"]), 2)
    assert lg["cap"] - 1.0 <= cap_used <= lg["cap"]

    assert any(p["rating"] >= 95 for p in teams["Quebec"]["players"])


def test_hartford_is_average_with_overpaid_players():
    lg = fresh_league()
    teams = lg["teams"]

    ratings = {name: avg([p["rating"] for p in t["players"]]) for name, t in teams.items()}
    league_avg = avg(list(ratings.values()))
    ranked = sorted(teams, key=lambda name: -ratings[name])
    assert 8 <= ranked.index("Hartford") + 1 <= 24, "Hartford should rank near the middle"
    assert abs(ratings["Hartford"] - league_avg) <= 5

    overpaid = [p for p in teams["Hartford"]["players"] if p["cap_hit"] >= 6.0 and p["rating"] < 80]
    assert 1 <= len(overpaid) <= 2
