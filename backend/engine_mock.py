import random

import league as league_mod

USER = league_mod.USER

# rival -> {"give": [...], "receive": [...]} for the currently open counter-offer
_pending: dict = {}

_LINES = {
    "Saskatoon": {
        "reject": [
            "We're rebuilding — that doesn't bring back nearly enough young talent or picks for us.",
            "Not close. We need futures, not what you're offering.",
        ],
        "counter": [
            "I can do this if you add {extra} — we need more futures.",
            "Close, but throw in {extra} and we have a deal.",
        ],
        "traded": [
            "Deal. This fits our timeline perfectly.",
            "Done. We'll take the picks and run.",
        ],
        "declined": [
            "Your loss. We'll see you at the deadline.",
            "Fine, walk away. The offer stands if you change your mind.",
        ],
    },
    "Quebec": {
        "reject": [
            "We're all-in on winning now. I'm not selling that for this.",
            "That doesn't move the needle for a contender. Pass.",
        ],
        "counter": [
            "I can do this if you add {extra} — we're not giving up a piece of our core for less.",
            "Add {extra} and we're talking. Otherwise, no.",
        ],
        "traded": [
            "Deal. This helps us right now, which is all that matters.",
            "Done. Championship window stays open.",
        ],
        "declined": [
            "Suit yourself. We're not desperate.",
            "No problem. We'll find this somewhere else.",
        ],
    },
    "Hartford": {
        "reject": [
            "You clearly don't understand how good my guy is. Pass.",
            "That's insulting, frankly. Try again with a real offer.",
        ],
        "counter": [
            "I can do this if you add {extra} — my guy is worth more than you think.",
            "Throw in {extra} and I'll consider it, but only because I'm feeling generous.",
        ],
        "traded": [
            "Fine. You're lucky I'm in a good mood today.",
            "Deal. Tell everyone who gave this up.",
        ],
        "declined": [
            "Typical. Nobody appreciates star power anymore.",
            "Whatever. His value only goes up from here.",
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


def run_offer(rival: str, text: str) -> dict:
    league = league_mod.load()

    if rival == USER or rival not in league["teams"]:
        return {
            "outcome": "invalid",
            "message": "",
            "errors": [f"Unknown rival team: {rival}"],
            "give": [],
            "receive": [],
        }

    _pending.pop(rival, None)

    user_team = league["teams"][USER]
    rival_team = league["teams"][rival]
    give, receive = _parse(text, user_team, rival_team)

    errors = league_mod.validate(league, rival, give, receive)
    if errors:
        return {"outcome": "invalid", "message": "", "errors": errors, "give": [], "receive": []}

    outcome = random.choices(["reject", "counter", "traded"], weights=[0.35, 0.40, 0.25])[0]

    if outcome == "reject":
        message = random.choice(_LINES[rival]["reject"])
        return {"outcome": "reject", "message": message, "errors": [], "give": [], "receive": []}

    if outcome == "traded":
        message = random.choice(_LINES[rival]["traded"])
        return {"outcome": "traded", "message": message, "errors": [], "give": give, "receive": receive}

    # outcome == "counter": find a validated extra ask from the user's own assets
    candidates = [a for a in _assets_of(user_team) if a not in give]
    for extra in candidates:
        counter_give = give + [extra]
        counter_receive = receive
        if league_mod.validate(league, rival, counter_give, counter_receive) == []:
            template = random.choice(_LINES[rival]["counter"])
            message = template.format(extra=extra)
            _pending[rival] = {"give": counter_give, "receive": counter_receive}
            return {
                "outcome": "counter",
                "message": message,
                "errors": [],
                "give": counter_give,
                "receive": counter_receive,
            }

    # no valid counter could be built - fall back to a flat rejection
    message = random.choice(_LINES[rival]["reject"])
    return {"outcome": "reject", "message": message, "errors": [], "give": [], "receive": []}


def run_respond(rival: str, choice: str) -> dict:
    league = league_mod.load()

    if rival == USER or rival not in league["teams"]:
        return {
            "outcome": "invalid",
            "message": "",
            "errors": [f"Unknown rival team: {rival}"],
            "give": [],
            "receive": [],
        }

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
        message = random.choice(_LINES[rival]["declined"])
        return {"outcome": "declined", "message": message, "errors": [], "give": [], "receive": []}

    if choice == "accept":
        errors = league_mod.validate(league, rival, pending["give"], pending["receive"])
        _pending.pop(rival, None)
        if errors:
            return {"outcome": "invalid", "message": "", "errors": errors, "give": [], "receive": []}
        message = random.choice(_LINES[rival]["traded"])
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
