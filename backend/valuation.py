import json
import re
from pathlib import Path

import league as league_mod

PERSONAS_PATH = Path(__file__).parent / "data" / "personas.json"

_PICK_RE = re.compile(r"^(.+) (\d{4}) (\d+)(?:st|nd|rd|th)$")
_PICK_BASE = {1: 1.0, 2: 0.5, 3: 0.3, 4: 0.2, 5: 0.12, 6: 0.08, 7: 0.05}


def load_personas() -> dict:
    with open(PERSONAS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def player_features(p: dict) -> dict:
    return {
        "now": p["rating"] / 99,
        "ceiling": p["potential"] / 99,
        "youth": max(0.0, min(1.0, (34 - p["age"]) / 16)),
        "efficiency": max(0.0, min(1.0, p["rating"] / p["cap_hit"] / 40)),
        "cap_cost": p["cap_hit"] / 10,
    }


def pick_value(name: str) -> float:
    m = _PICK_RE.match(name)
    year = int(m.group(2))
    round_ = int(m.group(3))
    base = _PICK_BASE[round_]
    return round(base * (0.9 ** (year - 2027)), 4)


def asset_value(asset, weights: dict) -> float:
    if isinstance(asset, dict):
        f = player_features(asset)
        return 100 * (
            f["now"] * weights["now"]
            + f["ceiling"] * weights["ceiling"]
            + f["youth"] * weights["youth"]
            + f["efficiency"] * weights["efficiency"]
            - f["cap_cost"] * weights["cap"]
        )
    return 100 * weights["picks"] * pick_value(asset)


def _resolve(team: dict, asset: str):
    for p in team["players"]:
        if p["name"] == asset:
            return p
    return asset


def evaluate_trade(league: dict, rival: str, give: list, receive: list) -> dict:
    personas = load_personas()
    persona = league["teams"][rival]["gm_persona"]
    weights = personas[persona]["weights"]
    thresholds = personas[persona]["thresholds"]

    user_team = league["teams"][league_mod.USER]
    rival_team = league["teams"][rival]

    received = [
        {"asset": a, "value": round(asset_value(_resolve(user_team, a), weights), 2)}
        for a in give
    ]
    sent = [
        {"asset": a, "value": round(asset_value(_resolve(rival_team, a), weights), 2)}
        for a in receive
    ]

    surplus = round(
        sum(r["value"] for r in received) - weights["own_bias"] * sum(s["value"] for s in sent),
        2,
    )

    if surplus >= thresholds["accept"]:
        verdict = "accept"
    elif surplus <= thresholds["reject"]:
        verdict = "reject"
    else:
        verdict = "counter"

    return {
        "persona": persona,
        "surplus": surplus,
        "received": received,
        "sent": sent,
        "verdict_hint": verdict,
    }
