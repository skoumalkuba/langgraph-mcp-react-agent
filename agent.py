"""ReAct agent postavený na LangGraph, nástroje získává z MCP serveru (stdio).

Spuštění:
    python src/agent.py                      # interaktivní režim
    python src/agent.py "Kolik je 15 % z 28990?"   # jednorázový dotaz
"""
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent

load_dotenv()

SERVER = str(Path(__file__).parent / "mcp_server.py")

SYSTEM_PROMPT = """Jsi užitečný asistent s přístupem k nástrojům. Odpovídej česky.
Postupuj metodou ReAct: uvažuj, zvol nástroj, vyhodnoť výsledek a opakuj, dokud nemáš odpověď.
- Dotazy na data e-shopu: nejdřív sql_schema, potom sql_query.
- Encyklopedická fakta: wikipedia_search. Aktuální informace: web_search.
- Výpočty: calculator (složitější matematika: wolfram_query).
Nevymýšlej si čísla; pokud nástroj selže, zkus jiný postup a řekni to uživateli."""


async def build_agent():
    client = MultiServerMCPClient(
        {"tools": {"command": sys.executable, "args": [SERVER], "transport": "stdio"}}
    )
    tools = await client.get_tools()
    llm = ChatAnthropic(model="claude-sonnet-4-5", temperature=0)
    return create_react_agent(
        llm, tools, prompt=SYSTEM_PROMPT, checkpointer=InMemorySaver()
    )


async def ask(agent, question: str, thread: str = "default") -> str:
    cfg = {"configurable": {"thread_id": thread}}
    final = ""
    async for step in agent.astream(
        {"messages": [("user", question)]}, cfg, stream_mode="values"
    ):
        msg = step["messages"][-1]
        for call in getattr(msg, "tool_calls", None) or []:
            print(f"  [tool] {call['name']}({call['args']})")
        if msg.type == "ai" and not getattr(msg, "tool_calls", None):
            final = msg.content if isinstance(msg.content, str) else "".join(
                b.get("text", "") for b in msg.content if isinstance(b, dict))
    return final


async def main() -> None:
    agent = await build_agent()
    if len(sys.argv) > 1:
        print(await ask(agent, " ".join(sys.argv[1:])))
        return
    print("Agent připraven (prázdný řádek = konec).")
    while (q := input("\nTy: ").strip()):
        print("\nAgent:", await ask(agent, q))


if __name__ == "__main__":
    asyncio.run(main())
