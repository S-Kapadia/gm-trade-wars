# MCP server exposing league tools to any MCP client.
from mcp.server.fastmcp import FastMCP

from tools import (
    get_player as lc_get_player,
    get_team_needs as lc_get_team_needs,
    evaluate_trade as lc_evaluate_trade,
)

mcp = FastMCP("league")


@mcp.tool()
def get_player(name: str) -> dict:
    """Look up a player by exact name. Returns their team, position, age,
    rating (OVR), potential (POT), and cap hit in $M."""
    return lc_get_player.func(name)


@mcp.tool()
def get_team_needs(team: str) -> dict:
    """Get a team's situation: GM persona, cap space in $M, roster size,
    players per position, and how many draft picks they own."""
    return lc_get_team_needs.func(team)


@mcp.tool()
def evaluate_trade(rival: str, give: list[str], receive: list[str]) -> dict:
    """Score a proposed trade from the rival GM's point of view.
    give = assets the USER sends. receive = assets the USER gets.
    Returns legality, the rival's surplus, and a verdict_hint."""
    return lc_evaluate_trade.func(rival, give, receive)


if __name__ == "__main__":
    mcp.run(transport="stdio")