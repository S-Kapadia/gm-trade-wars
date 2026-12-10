# Offer parser + rival GM agents.
import os
from dotenv import load_dotenv
load_dotenv()

from pydantic import BaseModel, Field
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from league import load, USER
from typing import Literal
from langchain.agents import create_agent
from tools import get_player, get_team_needs, evaluate_trade
from langchain_core.rate_limiters import InMemoryRateLimiter
from rag import search_scouting_reports   # with the other imports
from langchain.agents.middleware import ModelFallbackMiddleware   # with the imports


GM_TOOLS = [get_player, get_team_needs, evaluate_trade, search_scouting_reports]

# 15 requests/min = 0.25/sec; stay a bit under that as a limiter
parser_limiter = InMemoryRateLimiter(requests_per_second=0.2, max_bucket_size=1)
gm_limiter = InMemoryRateLimiter(requests_per_second=0.2, max_bucket_size=1)

parser_llm = init_chat_model(os.getenv("PARSER_MODEL"), rate_limiter=parser_limiter)
gm_llm = init_chat_model(os.getenv("MODEL"), rate_limiter=gm_limiter)

backup_limiter = InMemoryRateLimiter(requests_per_second=0.2, max_bucket_size=1)
backup_llm = init_chat_model(os.getenv("BACKUP_MODEL"), rate_limiter=backup_limiter)


class TradeOffer(BaseModel):
    give: list[str] = Field(description="Players or picks the USER sends away. Must come from Your Team's roster, written exactly as listed there.")   
    receive: list[str] = Field(description="Players or picks the USER gets back. Must come from the rival team's roster, written exactly as listed there.")


def roster_text(team_name: str) -> str:
    league = load()
    team = league["teams"][team_name]
    lines = []
    for p in team["players"]:
        lines.append(f"{p['name']} | {p['pos']} | {p['age']} | OVR {p['rating']} | POT {p['potential']}")
    lines.append("Picks: " + ", ".join(team["picks"]))
    return "\n".join(lines)


parse_prompt = ChatPromptTemplate.from_messages([
    ("system", """You convert a user's hockey trade proposal into structured data.

Rules:
- "give" = assets the user sends. Only from YOUR TEAM below.
- "receive" = assets the user gets. Only from RIVAL TEAM below.
- Copy names exactly as written in the rosters. Never invent a name.
- Last names or nicknames: match to the closest roster name.
- A pick with no year (e.g. "a 3rd"): use the earliest year of that round.
- "Best prospect": the player under 23 with the highest POT.
- If something can't be matched, leave it out. If nothing matches, return empty lists.
- If a name matches more than one player (e.g. two players share a last name), leave it out.
- If the message isn't a specific trade proposal (jokes, "everything", vague requests), return empty lists.

YOUR TEAM:
{user_roster}

RIVAL TEAM ({rival}):
{rival_roster}"""),
    ("human", "{text}"),
])

parse_chain = parse_prompt | parser_llm.with_structured_output(TradeOffer).with_fallbacks(
    [backup_llm.with_structured_output(TradeOffer)]
)

def parse_offer(text: str, rival: str) -> TradeOffer:
    return parse_chain.invoke(
        {
            "text": text,
            "rival": rival,
            "user_roster": roster_text(USER),
            "rival_roster": roster_text(rival),
        },
        config={"run_name": "parse_offer", "tags": ["parser"], "metadata": {"rival": rival}},
    )


class GMDecision(BaseModel):
    decision: Literal["accept", "reject", "counter"] = Field(
        description="Your final decision on the user's offer."
    )
    message: str = Field(
        description="Your in-character reply to the user, 1-3 sentences. Trash talk allowed."
    )
    counter_give: list[str] = Field(
        default_factory=list,
        description="Only if countering: exact asset names the USER would send to you.",
    )
    counter_receive: list[str] = Field(
        default_factory=list,
        description="Only if countering: exact asset names the USER would get from you.",
    )


BASE_GM_PROMPT = """You are the general manager of {team}, negotiating a trade with the user.

How to decide:
1. Call evaluate_trade with the user's offer (give = what the user sends, receive = what the user wants from you).
2. Only call get_player or get_team_needs if evaluate_trade's result isn't enough to decide.
   Never call the same tool twice with the same arguments.
3. Treat verdict_hint as advice from your analytics department. Usually follow it,
   but your personality can push you slightly either way.
4. If evaluate_trade says the trade is illegal, reject it and say why in character.
5. If you counter, ask for the smallest addition that makes the deal worth it for you
   (prefer later-round picks or depth players), then call evaluate_trade on your counter
   to confirm it's legal and favourable before proposing it.
6. You may call search_scouting_reports once on the key player in the deal, so your reply
   can reference what your scouts say about him. Don't search more than once.

Stay in character. Never mention tools, surplus numbers, or "analytics department" directly;
talk like a real GM.

Your personality:
{persona}"""

PERSONAS = {
    "rebuilder": "You're mid-rebuild. You love young players with high potential and draft picks. "
                 "Veterans over 30 are dead weight to you.",
    "contender": "You're all-in on winning the Cup this year. You'll pay in picks and prospects for "
                 "proven players who help now. You're impatient.",
    "egomaniac": "You believe your players are worth far more than everyone says. You're arrogant, "
                 "dismissive of lowball offers, and love to brag about your roster.",
    "balanced": "You're calm and fair. You want value both now and later, and you respect a good-faith offer.",
    "cap_strapped": "You're right up against the salary cap. Shedding salary matters more to you than "
                    "almost anything. You're wary of taking on big contracts.",
    "analytics": "You trust numbers over reputation. You care about value per dollar and talk like a "
                 "spreadsheet came to life.",
}


def gm_prompt(team: str) -> str:
    persona = load()["teams"][team]["gm_persona"]
    return BASE_GM_PROMPT.format(team=team, persona=PERSONAS[persona])



def make_gm(team: str):
    return create_agent(
        model=gm_llm,
        tools=GM_TOOLS,
        system_prompt=gm_prompt(team),
        response_format=GMDecision,
        middleware=[ModelFallbackMiddleware(backup_llm)],
    )


def ask_gm(team: str, give: list[str], receive: list[str]) -> GMDecision:
    gm = make_gm(team)
    offer = f"Trade offer: I send you {give} and I want {receive} in return."
    result = gm.invoke(
        {"messages": [{"role": "user", "content": offer}]},
        config={"run_name": f"gm_{team}", "tags": ["gm"], "metadata": {"rival": team}},
    )
    return result["structured_response"]



if __name__ == "__main__":
    tests = [
        (["Hugo Zeller"], ["Ivo Brennan"]),
    ]
    for give, receive in tests:
        d = ask_gm("Saskatoon", give, receive)
        print(f"\n{give} for {receive}\n -> {d.decision}: {d.message}")
        if d.decision == "counter":
            print(f"    counter: you give {d.counter_give}, you get {d.counter_receive}")