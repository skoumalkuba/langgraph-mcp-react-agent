"""MCP server vystavující nástroje pro agenta (FastMCP, transport stdio).

Nástroje:
  - sql_schema / sql_query : read-only SQLite databáze (e-shop)
  - wikipedia_search       : shrnutí článku z Wikipedie
  - web_search             : Tavily web search
  - calculator             : bezpečná kalkulačka (AST)
  - wolfram_query          : Wolfram Alpha (volitelné, vyžaduje klíč)
"""
import ast
import operator
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).parent.parent / "data" / "shop.db"))

mcp = FastMCP("agent-tools")


# --------------------------------------------------------------------- SQL
def _connect_ro() -> sqlite3.Connection:
    # mode=ro zajistí, že agent nemůže data měnit
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


@mcp.tool()
def sql_schema() -> str:
    """Vrátí schéma SQLite databáze (tabulky a sloupce). Zavolej před psaním SQL dotazu."""
    with _connect_ro() as con:
        rows = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    return "\n\n".join(r[0] for r in rows)


@mcp.tool()
def sql_query(query: str) -> str:
    """Spustí READ-ONLY SQL dotaz (SELECT) nad SQLite databází e-shopu a vrátí max 50 řádků."""
    q = query.strip().rstrip(";")
    if not q.lower().startswith(("select", "with")):
        return "Chyba: povoleny jsou pouze SELECT dotazy."
    try:
        with _connect_ro() as con:
            cur = con.execute(q)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchmany(50)
    except sqlite3.Error as e:
        return f"SQL chyba: {e}"
    if not rows:
        return "Dotaz nevrátil žádné řádky."
    lines = [" | ".join(cols)] + [" | ".join(str(v) for v in r) for r in rows]
    return "\n".join(lines)


# --------------------------------------------------------------- Wikipedia
@mcp.tool()
def wikipedia_search(title: str, lang: str = "cs", sentences: int = 8) -> str:
    """Vrátí shrnutí článku z Wikipedie podle názvu. lang: 'cs' nebo 'en'."""
    import wikipediaapi

    wiki = wikipediaapi.Wikipedia(user_agent="agent-homework/1.0", language=lang)
    page = wiki.page(title)
    if not page.exists():
        return f"Článek '{title}' ({lang}) nebyl nalezen. Zkus jiný název nebo jazyk."
    summary = " ".join(page.summary.split(". ")[:sentences])
    return f"{page.title}\n{summary}\nURL: {page.fullurl}"


# ------------------------------------------------------------------ Tavily
@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Vyhledá aktuální informace na webu (Tavily). Použij pro novinky a data, která nejsou ve Wikipedii."""
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return "Chyba: TAVILY_API_KEY není nastaven."
    from tavily import TavilyClient

    res = TavilyClient(api_key=key).search(query, max_results=max_results)
    return "\n\n".join(
        f"{r['title']}\n{r['url']}\n{r['content']}" for r in res.get("results", [])
    ) or "Žádné výsledky."


# -------------------------------------------------------------- Calculator
_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("příliš velký exponent")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("nepodporovaný výraz")


@mcp.tool()
def calculator(expression: str) -> str:
    """Vyhodnotí matematický výraz, např. '(12.5 * 4) / 3 + 2**8'. Podporuje + - * / // % **."""
    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except Exception as e:  # noqa: BLE001
        return f"Chyba výpočtu: {e}"


# ------------------------------------------------------------ Wolfram Alpha
@mcp.tool()
def wolfram_query(query: str) -> str:
    """Zeptá se Wolfram Alpha (složitější matematika, jednotky, fakta). Dotaz anglicky."""
    app_id = os.getenv("WOLFRAM_APP_ID")
    if not app_id:
        return "Wolfram Alpha není nakonfigurována (WOLFRAM_APP_ID). Použij calculator."
    import wolframalpha

    res = wolframalpha.Client(app_id).query(query)
    out = [f"{p.title}: {s.plaintext}" for p in res.pods for s in p.subpods if s.plaintext]
    return "\n".join(out[:6]) or "Wolfram Alpha nenašla odpověď."


if __name__ == "__main__":
    mcp.run(transport="stdio")
