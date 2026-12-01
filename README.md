# ReAct agent s nástroji (LangGraph + MCP + Claude)

Agent odpovídající na dotazy pomocí LLM (Anthropic Claude) a nástrojů, které jsou
vystavené jako **MCP server** (FastMCP, stdio), nikoli jako framework-specific tooly.

## Architektura

```
uživatel ──► LangGraph ReAct agent (src/agent.py) ──► Claude (rozhoduje o krocích)
                    │  langchain-mcp-adapters
                    ▼
            MCP server (src/mcp_server.py)
   ┌────────┬──────────────┬───────────┬────────────┬────────────┐
 sql_*   wikipedia_search  web_search  calculator  wolfram_query
(SQLite)   (Wikipedia)     (Tavily)    (AST)       (Wolfram Alpha)
```

- **Typ agenta:** ReAct (myšlenka → akce → pozorování), `create_react_agent` z LangGraph.
- **Paměť:** `InMemorySaver` (konverzace v rámci jednoho vlákna).
- **Bezpečnost:** SQL je otevřené v režimu `mode=ro` a povoluje jen `SELECT`;
  kalkulačka používá AST, ne `eval`.

## Spuštění

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # doplň ANTHROPIC_API_KEY a TAVILY_API_KEY
python src/seed_db.py       # vytvoří ukázkovou DB e-shopu
python src/agent.py         # interaktivně
python src/agent.py "Které město má nejvyšší tržby a kolik je to v EUR při kurzu 25?"
```

## Ukázkové dotazy

- „Kteří 3 zákazníci utratili nejvíc?" (SQL)
- „Kdo byl Alan Turing a kdy se narodil?" (Wikipedia)
- „Jaké jsou nejnovější zprávy o LangGraphu?" (Tavily)
- „Tržby kategorie Audio vynásob kurzem 0,04" (SQL + kalkulačka)

MCP server lze použít i samostatně (např. v Claude Desktop): `python src/mcp_server.py`.
