import copy

import league
import valuation


def fresh_league():
    return copy.deepcopy(league.load())


def test_rebuilder_values_young_high_potential_player_more_than_contender():
    personas = valuation.load_personas()
    young_star = {"name": "Prospect", "pos": "C", "age": 20, "cap_hit": 2.5, "rating": 75, "potential": 90}

    rebuilder_value = valuation.asset_value(young_star, personas["rebuilder"]["weights"])
    contender_value = valuation.asset_value(young_star, personas["contender"]["weights"])

    assert rebuilder_value > contender_value


def test_contender_values_veteran_star_more_than_rebuilder():
    personas = valuation.load_personas()
    veteran_star = {"name": "Veteran", "pos": "C", "age": 31, "cap_hit": 7.0, "rating": 87, "potential": 87}

    contender_value = valuation.asset_value(veteran_star, personas["contender"]["weights"])
    rebuilder_value = valuation.asset_value(veteran_star, personas["rebuilder"]["weights"])

    assert contender_value > rebuilder_value


def test_egomaniac_surplus_lower_than_balanced_for_same_trade():
    lg = fresh_league()
    give_name = lg["teams"]["Your Team"]["players"][0]["name"]
    receive_name = lg["teams"]["Saskatoon"]["players"][0]["name"]

    lg["teams"]["Saskatoon"]["gm_persona"] = "egomaniac"
    egomaniac_result = valuation.evaluate_trade(lg, "Saskatoon", [give_name], [receive_name])

    lg["teams"]["Saskatoon"]["gm_persona"] = "balanced"
    balanced_result = valuation.evaluate_trade(lg, "Saskatoon", [give_name], [receive_name])

    assert egomaniac_result["surplus"] < balanced_result["surplus"]


def test_first_round_pick_worth_more_than_seventh():
    first = valuation.pick_value("Saskatoon 2027 1st")
    seventh = valuation.pick_value("Saskatoon 2027 7th")
    assert first > seventh


def test_earlier_year_pick_worth_more_than_later_year_same_round():
    pick_2027 = valuation.pick_value("Saskatoon 2027 2nd")
    pick_2030 = valuation.pick_value("Saskatoon 2030 2nd")
    assert pick_2027 > pick_2030


def test_verdict_thresholds():
    personas = valuation.load_personas()
    weights = personas["balanced"]["weights"]
    thresholds = personas["balanced"]["thresholds"]

    assert thresholds["accept"] == 5
    assert thresholds["reject"] == -15

    lg = fresh_league()
    lg["teams"]["Saskatoon"]["gm_persona"] = "balanced"
    your_team = lg["teams"]["Your Team"]
    saskatoon = lg["teams"]["Saskatoon"]

    worst_your_pick = "Your Team 2030 7th"
    worst_sask_pick = "Saskatoon 2030 7th"
    best_sask_player = max(saskatoon["players"], key=lambda p: p["rating"])["name"]
    best_your_player = max(your_team["players"], key=lambda p: p["rating"])["name"]

    # a lopsided ask (give a cheap pick, receive the rival's best player) should reject
    reject_result = valuation.evaluate_trade(lg, "Saskatoon", [worst_your_pick], [best_sask_player])
    assert reject_result["verdict_hint"] == "reject"

    # giving up a strong player for a weak pick should be an easy accept for the rival
    accept_result = valuation.evaluate_trade(lg, "Saskatoon", [best_your_player], [worst_sask_pick])
    assert accept_result["verdict_hint"] == "accept"
