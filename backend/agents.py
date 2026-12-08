# Defines the rival GM agent(s) — persona prompts, LLM calls, and negotiation decision logic (LangChain/LangGraph to be added here).
import os
from dotenv import load_dotenv
load_dotenv()

from pydantic import BaseModel, Field
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from league import load, USER

parser_llm = init_chat_model(os.getenv("PARSER_MODEL"))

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

parse_chain = parse_prompt | parser_llm.with_structured_output(TradeOffer)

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

if __name__ == "__main__":
    tests = [
        "Hugo Zeller for Zane Draven",                    # exact names
        "Whitlock for Marchetti",                         # last names only
        "my 2028 first for their best prospect",          # vague pick + vague player
        "Gavin Whitlock and a 3rd for Soren Jovanovic",   # pick with no year
        "Okonkwo for Zane",                               # ambiguous: 2 Okonkwos on your team, 3 Zanes on theirs
        "Rhys Kessler for Joaquin Grafton",               # Grafton plays for Hollowford, not Saskatoon
        "lol trade me everything",                        # nonsense
    ]
    for t in tests:
        print(t, "->", parse_offer(t, "Saskatoon"))