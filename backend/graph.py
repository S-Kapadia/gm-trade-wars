# LangGraph graph wiring together agents.py nodes and tools.py tools into the real negotiation engine.
# LangGraph trade flow: parse -> validate -> GM -> counter (human-in-the-loop) -> apply.
from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import interrupt
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from agents import parse_offer, make_gm
from league import load, save, validate, simulate


class TradeState(TypedDict):
    text: str                      # the user's raw offer text
    rival: str                     # which GM we're talking to
    give: list[str]                # parsed: what the user sends
    receive: list[str]             # parsed: what the user gets
    errors: list[str]              # validation errors, if any
    decision: dict | None          # the GM's decision (as a dict)
    outcome: str | None            # final result: invalid / reject / traded / declined
    messages: Annotated[list, add_messages]  # negotiation history with this GM

def parse_node(state: TradeState) -> dict:
    offer = parse_offer(state["text"], state["rival"])
    return {"give": offer.give, "receive": offer.receive}


def validate_node(state: TradeState) -> dict:
    errors = validate(load(), state["rival"], state["give"], state["receive"])
    return {"errors": errors, "outcome": "invalid" if errors else None}


def gm_node(state: TradeState) -> dict:
    ask = HumanMessage(
        f"Trade offer: I send you {state['give']} and I want {state['receive']} in return."
    )
    gm = make_gm(state["rival"])
    result = gm.invoke({"messages": state["messages"] + [ask]})
    d = result["structured_response"]
    return {
        "decision": d.model_dump(),
        "outcome": d.decision,
        "messages": [ask, AIMessage(d.message)],
    }


def counter_node(state: TradeState) -> dict:
    d = state["decision"]
    choice = interrupt({
        "message": d["message"],
        "give": d["counter_give"],
        "receive": d["counter_receive"],
    })
    if choice == "accept":
        return {"give": d["counter_give"], "receive": d["counter_receive"], "outcome": "accept"}
    return {"outcome": "declined", "messages": [HumanMessage("I decline your counter-offer.")]}


def apply_node(state: TradeState) -> dict:
    league = load()
    errors = validate(league, state["rival"], state["give"], state["receive"])
    if errors:
        return {"errors": errors, "outcome": "invalid"}
    save(simulate(league, state["rival"], state["give"], state["receive"]))
    return {"outcome": "traded"}


def route_after_validate(state: TradeState) -> str:
    return END if state["errors"] else "gm"


def route_after_gm(state: TradeState) -> str:
    return {"accept": "apply", "counter": "counter"}.get(state["outcome"], END)


def route_after_counter(state: TradeState) -> str:
    return "apply" if state["outcome"] == "accept" else END


def route_start(state: TradeState) -> str:
    # Structured offer from the UI (exact names already) -> skip the parser
    return "validate" if state.get("give") or state.get("receive") else "parse"


builder = StateGraph(TradeState)
builder.add_node("parse", parse_node)
builder.add_node("validate", validate_node)
builder.add_node("gm", gm_node)
builder.add_node("counter", counter_node)
builder.add_node("apply", apply_node)

builder.add_conditional_edges(START, route_start, ["parse", "validate"])
builder.add_edge("parse", "validate")
builder.add_conditional_edges("validate", route_after_validate, ["gm", END])
builder.add_conditional_edges("gm", route_after_gm, ["apply", "counter", END])
builder.add_conditional_edges("counter", route_after_counter, ["apply", END])
builder.add_edge("apply", END)

graph = builder.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    from langgraph.types import Command

    print(graph.get_graph().draw_mermaid())   # paste into mermaid.live to see the graph

    config = {"configurable": {"thread_id": "saskatoon-test-1"}, "run_name": "trade_Saskatoon"}
    fresh = {"rival": "Saskatoon", "errors": [], "decision": None, "outcome": None}

    # Offer 1
    r = graph.invoke({**fresh, "text": "Gavin Whitlock for Soren Jovanovic"}, config)
    if "__interrupt__" in r:
        print("COUNTER:", r["__interrupt__"][0].value)
        r = graph.invoke(Command(resume="decline"), config)
    print("Offer 1 outcome:", r["outcome"], "|", (r.get("decision") or {}).get("message"))

    # Offer 2, same thread: does the GM remember offer 1?
    r = graph.invoke({**fresh, "text": "Fine, Gavin Whitlock and a 7th for Soren Jovanovic"}, config)
    if "__interrupt__" in r:
        print("COUNTER:", r["__interrupt__"][0].value)
        r = graph.invoke(Command(resume="decline"), config)
    print("Offer 2 outcome:", r["outcome"], "|", (r.get("decision") or {}).get("message"))