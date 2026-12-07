import copy
import json
from pathlib import Path

USER = "Your Team"

DATA_DIR = Path(__file__).parent / "data"
DATA_PATH = DATA_DIR / "teams.json"
SEED_PATH = DATA_DIR / "teams.seed.json"

MIN_ROSTER = 6
MAX_ROSTER = 12


def load() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save(league: dict) -> None:
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(league, f, indent=2)


def reset() -> dict:
    with open(SEED_PATH, "r", encoding="utf-8") as f:
        seed = json.load(f)
    save(seed)
    return seed


def cap_used(team: dict) -> float:
    return round(sum(p["cap_hit"] for p in team["players"]), 2)


def owns(team: dict, asset: str) -> bool:
    if any(p["name"] == asset for p in team["players"]):
        return True
    return asset in team["picks"]


def _classify(team: dict, asset: str):
    for p in team["players"]:
        if p["name"] == asset:
            return ("player", p)
    if asset in team["picks"]:
        return ("pick", asset)
    return (None, None)


def validate(league: dict, rival: str, give: list, receive: list) -> list:
    errors = []

    if rival == USER or rival not in league["teams"]:
        errors.append(f"Unknown team: {rival}")
        return errors

    user_team = league["teams"][USER]
    rival_team = league["teams"][rival]

    if not give:
        errors.append("You must offer at least one asset.")
    if not receive:
        errors.append("You must request at least one asset in return.")

    for asset in give:
        if not owns(user_team, asset):
            errors.append(f"Your team does not own {asset}.")
    for asset in receive:
        if not owns(rival_team, asset):
            errors.append(f"{rival} does not own {asset}.")

    give_classified = [_classify(user_team, a) for a in give]
    receive_classified = [_classify(rival_team, a) for a in receive]

    give_players = [p for kind, p in give_classified if kind == "player"]
    receive_players = [p for kind, p in receive_classified if kind == "player"]

    user_cap_after = round(
        cap_used(user_team)
        - sum(p["cap_hit"] for p in give_players)
        + sum(p["cap_hit"] for p in receive_players),
        2,
    )
    rival_cap_after = round(
        cap_used(rival_team)
        - sum(p["cap_hit"] for p in receive_players)
        + sum(p["cap_hit"] for p in give_players),
        2,
    )

    cap = league["cap"]
    if user_cap_after > cap + 1e-9:
        errors.append(
            f"This trade would put your team over the cap (${user_cap_after}M used, cap is ${cap}M)."
        )
    if rival_cap_after > cap + 1e-9:
        errors.append(f"{rival} would exceed the salary cap with this trade.")

    user_roster_after = len(user_team["players"]) - len(give_players) + len(receive_players)
    rival_roster_after = len(rival_team["players"]) - len(receive_players) + len(give_players)

    if not (MIN_ROSTER <= user_roster_after <= MAX_ROSTER):
        errors.append(
            f"This trade would leave your roster at {user_roster_after} players (must be {MIN_ROSTER}-{MAX_ROSTER})."
        )
    if not (MIN_ROSTER <= rival_roster_after <= MAX_ROSTER):
        errors.append(
            f"This trade would leave {rival}'s roster at {rival_roster_after} players (must be {MIN_ROSTER}-{MAX_ROSTER})."
        )

    return errors


def simulate(league: dict, rival: str, give: list, receive: list) -> dict:
    new_league = copy.deepcopy(league)
    user_team = new_league["teams"][USER]
    rival_team = new_league["teams"][rival]

    for asset in give:
        kind, obj = _classify(user_team, asset)
        if kind == "player":
            user_team["players"].remove(obj)
            rival_team["players"].append(obj)
        elif kind == "pick":
            user_team["picks"].remove(obj)
            rival_team["picks"].append(obj)

    for asset in receive:
        kind, obj = _classify(rival_team, asset)
        if kind == "player":
            rival_team["players"].remove(obj)
            user_team["players"].append(obj)
        elif kind == "pick":
            rival_team["picks"].remove(obj)
            user_team["picks"].append(obj)

    return new_league
