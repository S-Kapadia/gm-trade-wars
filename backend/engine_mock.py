import random

import league as league_mod
import valuation

USER = league_mod.USER

# rival -> {"give": [...], "receive": [...]} for the currently open counter-offer
_pending: dict = {}

_LINES = {
    "rebuilder": {
        "reject": [
            "We're not selling our future for short-term pieces.",
            "That doesn't bring back enough youth or picks for our rebuild.",
        ],
        "counter": [
            "We like the pieces, but we need more futures to make this work.",
            "Sweeten this with another asset and we're close.",
        ],
        "traded": [
            "Deal. This fits our timeline and brings back exactly what we need.",
            "Done — restocking the cupboard with future assets.",
        ],
        "declined": [
            "Fine, we'll keep developing internally.",
            "No rush — we're building for the long term anyway.",
        ],
    },
    "contender": {
        "reject": [
            "We're not selling a piece of our core for this.",
            "That doesn't help us win now. Pass.",
        ],
        "counter": [
            "We need a bit more to pull the trigger on this.",
            "Close, but add something more and we have a deal.",
        ],
        "traded": [
            "Deal — this helps us win right now.",
            "Done. Championship window stays open.",
        ],
        "declined": [
            "No problem, we're not desperate.",
            "We'll find this somewhere else.",
        ],
    },
    "egomaniac": {
        "reject": [
            "You clearly don't understand how good my guys are. Pass.",
            "That's insulting. Try again.",
        ],
        "counter": [
            "I'll need more to let my guy walk out the door.",
            "Add a bit more — my players are worth a premium.",
        ],
        "traded": [
            "Fine, you got lucky today.",
            "Deal. Tell everyone who gave this up.",
        ],
        "declined": [
            "Typical. Nobody appreciates star power.",
            "Whatever — his value only goes up from here.",
        ],
    },
    "balanced": {
        "reject": [
            "That doesn't quite work for us on either side.",
            "We'll pass on this one.",
        ],
        "counter": [
            "We're close — add a little more and we're there.",
            "Almost there, just needs a bit more.",
        ],
        "traded": [
            "Deal, that works for both sides.",
            "Done — fair trade for everyone.",
        ],
        "declined": [
            "No hard feelings, maybe another time.",
            "We'll keep the door open for next time.",
        ],
    },
    "cap_strapped": {
        "reject": [
            "We're too tight against the cap for this one.",
            "Can't make the money work on our end.",
        ],
        "counter": [
            "We need more value to make the cap math work.",
            "Add a bit more — we're squeezed against the cap.",
        ],
        "traded": [
            "Deal — the cap number works for us.",
            "Done, that fits under our cap.",
        ],
        "declined": [
            "Understood, the cap situation is tough right now.",
            "We'll have to pass for now.",
        ],
    },
    "analytics": {
        "reject": [
            "The numbers don't support this trade for us.",
            "Our models say no on this one.",
        ],
        "counter": [
            "The numbers need a bit more on your side.",
            "Add some value and the model says yes.",
        ],
        "traded": [
            "Deal — the numbers line up.",
            "Done, this checks out across our models.",
        ],
        "declined": [
            "The data says we're fine walking away.",
            "No deal — the numbers don't move for us.",
        ],
    },
}


def _assets_of(team: dict) -> list:
    return [p["name"] for p in team["players"]] + list(team["picks"])


def _parse(text: str, user_team: dict, rival_team: dict):
    lower = text.lower()
    give = [a for a in _assets_of(user_team) if a.lower() in lower]
    receive = [a for a in _assets_of(rival_team) if a.lower() in lower]
    return give, receive


def _unknown_rival(rival: str) -> dict:
    return {
        "outcome": "invalid",
        "message": "",
        "errors": [f"Unknown rival team: {rival}"],
        "give": [],
        "receive": [],
    }


def _build_counter(league: dict, rival: str, user_team: dict, give: list, receive: list, persona: str):
    personas = valuation.load_personas()
    weights = personas[persona]["weights"]
    accept_threshold = personas[persona]["thresholds"]["accept"]

    candidates = [a for a in _assets_of(user_team) if a not in give]
    candidates.sort(key=lambda a: valuation.asset_value(
        next((p for p in user_team["players"] if p["name"] == a), a), weights
    ))

    counter_give = list(give)
    for extra in candidates:
        tentative_give = counter_give + [extra]
        if league_mod.validate(league, rival, tentative_give, receive) == []:
            counter_give = tentative_give
            surplus = valuation.evaluate_trade(league, rival, counter_give, receive)["surplus"]
            if surplus >= accept_threshold:
                return counter_give

    return None


def run_offer(rival: str, text: str = "", give: list[str] | None = None,
              receive: list[str] | None = None) -> dict:
    league = league_mod.load()

    if rival == USER or rival not in league["teams"]:
        return _unknown_rival(rival)

    _pending.pop(rival, None)

    user_team = league["teams"][USER]
    rival_team = league["teams"][rival]
    persona = rival_team["gm_persona"]
    if give or receive:
        give, receive = give or [], receive or []
    else:
        give, receive = _parse(text, user_team, rival_team)

    errors = league_mod.validate(league, rival, give, receive)
    if errors:
        return {"outcome": "invalid", "message": "", "errors": errors, "give": [], "receive": []}

    verdict = valuation.evaluate_trade(league, rival, give, receive)["verdict_hint"]

    if verdict == "accept":
        message = random.choice(_LINES[persona]["traded"])
        return {"outcome": "traded", "message": message, "errors": [], "give": give, "receive": receive}

    if verdict == "reject":
        message = random.choice(_LINES[persona]["reject"])
        return {"outcome": "reject", "message": message, "errors": [], "give": [], "receive": []}

    # verdict == "counter": try to build a validated, accept-worthy counter
    counter_give = _build_counter(league, rival, user_team, give, receive, persona)
    if counter_give is None:
        message = random.choice(_LINES[persona]["reject"])
        return {"outcome": "reject", "message": message, "errors": [], "give": [], "receive": []}

    message = random.choice(_LINES[persona]["counter"])
    _pending[rival] = {"give": counter_give, "receive": receive}
    return {
        "outcome": "counter",
        "message": message,
        "errors": [],
        "give": counter_give,
        "receive": receive,
    }


def run_respond(rival: str, choice: str) -> dict:
    league = league_mod.load()

    if rival == USER or rival not in league["teams"]:
        return _unknown_rival(rival)

    persona = league["teams"][rival]["gm_persona"]
    pending = _pending.get(rival)
    if pending is None:
        return {
            "outcome": "invalid",
            "message": "",
            "errors": [f"No pending offer from {rival} to respond to."],
            "give": [],
            "receive": [],
        }

    if choice == "decline":
        _pending.pop(rival, None)
        message = random.choice(_LINES[persona]["declined"])
        return {"outcome": "declined", "message": message, "errors": [], "give": [], "receive": []}

    if choice == "accept":
        errors = league_mod.validate(league, rival, pending["give"], pending["receive"])
        _pending.pop(rival, None)
        if errors:
            return {"outcome": "invalid", "message": "", "errors": errors, "give": [], "receive": []}
        message = random.choice(_LINES[persona]["traded"])
        return {
            "outcome": "traded",
            "message": message,
            "errors": [],
            "give": pending["give"],
            "receive": pending["receive"],
        }

    return {
        "outcome": "invalid",
        "message": "",
        "errors": ["choice must be 'accept' or 'decline'."],
        "give": [],
        "receive": [],
    }
