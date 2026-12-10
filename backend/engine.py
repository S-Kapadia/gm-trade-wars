# Real LLM-powered implementation of run_offer/run_respond (same contract as engine_mock.py), built with graph.py.
# Real LLM-powered engine: same contract as engine_mock, backed by the LangGraph trade flow.
from langgraph.types import Command

from graph import graph
from league import load, USER


def _config(rival: str) -> dict:
    return {
        "configurable": {"thread_id": rival},
        "metadata": {"thread_id": rival, "rival": rival},
        "run_name": f"trade_{rival}",
    }


def _result(outcome, message="", errors=None, give=None, receive=None) -> dict:
    return {"outcome": outcome, "message": message, "errors": errors or [],
            "give": give or [], "receive": receive or []}


def _to_contract(r: dict) -> dict:
    if "__interrupt__" in r:
        v = r["__interrupt__"][0].value
        return _result("counter", v["message"], give=v["give"], receive=v["receive"])

    outcome = r.get("outcome")
    message = (r.get("decision") or {}).get("message", "")
    if outcome == "invalid":
        return _result("invalid", errors=r.get("errors", []))
    if outcome == "traded":
        return _result("traded", message, give=r["give"], receive=r["receive"])
    if outcome == "declined":
        return _result("declined")
    return _result("reject", message)


def _bad_rival(rival: str) -> bool:
    return rival == USER or rival not in load()["teams"]


def run_offer(rival: str, text: str = "", give: list[str] | None = None,
              receive: list[str] | None = None) -> dict:
    if _bad_rival(rival):
        return _result("invalid", errors=[f"Unknown team '{rival}'."])
    fresh = {"text": text, "rival": rival, "errors": [], "decision": None,
             "outcome": None, "give": give or [], "receive": receive or []}
    return _to_contract(graph.invoke(fresh, _config(rival)))


def run_respond(rival: str, choice: str) -> dict:
    if _bad_rival(rival):
        return _result("invalid", errors=[f"Unknown team '{rival}'."])
    if choice not in ("accept", "decline"):
        return _result("invalid", errors=["Choice must be 'accept' or 'decline'."])
    if not graph.get_state(_config(rival)).next:
        return _result("invalid", errors=["There's no counter-offer waiting for a reply."])
    return _to_contract(graph.invoke(Command(resume=choice), _config(rival)))