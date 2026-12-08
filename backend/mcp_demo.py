# Connects a GM agent to the league MCP server instead of using in-process tools.
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

from agents import gm_llm, gm_prompt, GMDecision
from rag import search_scouting_reports

SERVER = str(Path(__file__).parent / "league_mcp.py")


async def main():
    client = MultiServerMCPClient({
        "league": {
            "command": sys.executable,   # the venv's python
            "args": [SERVER],
            "transport": "stdio",
        }
    })
    mcp_tools = await client.get_tools()
    print("Tools discovered over MCP:", [t.name for t in mcp_tools])

    gm = create_agent(
        model=gm_llm,
        tools=mcp_tools + [search_scouting_reports],
        system_prompt=gm_prompt("Saskatoon"),
        response_format=GMDecision,
    )
    offer = "Trade offer: I send you ['Hugo Zeller'] and I want ['Ivo Brennan'] in return."
    result = await gm.ainvoke(
        {"messages": [{"role": "user", "content": offer}]},
        config={"run_name": "gm_Saskatoon_mcp", "tags": ["gm", "mcp"]},
    )
    d = result["structured_response"]
    print(f"\n-> {d.decision}: {d.message}")


if __name__ == "__main__":
    asyncio.run(main())