# LangChain tool definitions the agent(s) will call (e.g. validate_trade, simulate_trade, lookup_scouting_report).
from langchain.tools import tool
from league import load
from langsmith import traceable
from league import validate                       # add to your league import
from valuation import evaluate_trade as _evaluate_trade


@tool
def get_player(name: str) -> dict:
    """Look up a player by exact name. Returns their team, position, age,
    rating (OVR), potential (POT), and cap hit in $M."""
    league = load()
    for team_name, team in league["teams"].items():
        for p in team["players"]:
            if p["name"].lower() == name.lower():
                return {**p, "team": team_name}
    return {"error": f"No player named '{name}'. Use the exact full name."}



from collections import Counter
from league import cap_used   # add to your existing league import


@tool
def get_team_needs(team: str) -> dict:
    """Get a team's situation: GM persona, cap space in $M, roster size,
    players per position, and how many draft picks they own."""
    league = load()
    if team not in league["teams"]:
        return {"error": f"No team named '{team}'."}
    t = league["teams"][team]
    return {
        "team": team,
        "persona": t.get("gm_persona", "none"),
        "cap_space": round(league["cap"] - cap_used(t), 2),
        "roster_size": len(t["players"]),
        "positions": dict(Counter(p["pos"] for p in t["players"])),
        "num_picks": len(t["picks"]),
        "first_round_picks": [pk for pk in t["picks"] if pk.endswith("1st")],
    }

# Wrap the plain-Python valuation so it shows up as its own step in LangSmith traces
traced_valuation = traceable(name="valuation", run_type="chain")(_evaluate_trade)


@tool
def evaluate_trade(rival: str, give: list[str], receive: list[str]) -> dict:
    """Score a proposed trade from the rival GM's point of view.
    give = assets the USER sends to the rival. receive = assets the USER gets from the rival.
    Returns legality errors (if any), the rival's surplus (positive = good for the rival),
    per-asset values, and a verdict_hint: accept, counter, or reject."""
    league = load()
    errors = validate(league, rival, give, receive)
    if errors:
        return {"legal": False, "errors": errors}
    result = traced_valuation(league, rival, give, receive)
    return {"legal": True, **result}


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    print(get_player.name)
    print(get_player.description)
    print(get_player.args)
    print(get_player.invoke({"name": "Ivo Brennan"}))
    print(get_player.invoke({"name": "Wayne Gretzky"}))
    print(get_team_needs.invoke({"team": "Saskatoon"}))
    print(get_team_needs.invoke({"team": "Toronto"}))
    print(evaluate_trade.invoke({"rival": "Saskatoon", "give": ["Hugo Zeller"], "receive": ["Ivo Brennan"]}))
    print(evaluate_trade.invoke({"rival": "Saskatoon", "give": ["Aldo Okonkwo", "Your Team 2027 1st"], "receive": ["Zane Draven"]}))
    print(evaluate_trade.invoke({"rival": "Saskatoon", "give": ["Wayne Gretzky"], "receive": ["Ivo Brennan"]}))