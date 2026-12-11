import json
import os
import re
import sys

from dotenv import load_dotenv
from langchain_community.utilities import SQLDatabase
from langchain_core.messages import HumanMessage, SystemMessage

from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json

load_dotenv()

llm = get_llm(temperature=0)


def _get_database() -> SQLDatabase:
    db_uri = os.getenv("DATABASE_URL", "sqlite:///trademindAi.db")
    return SQLDatabase.from_uri(
        db_uri,
        include_tables=["products"],
        sample_rows_in_table_info=2,
    )


def _is_safe_select(sql: str) -> bool:
    """Ensures the generated SQL is strictly a read-only SELECT statement."""
    cleaned = sql.strip().rstrip(";").strip()
    upper = cleaned.upper()
    if not upper.startswith("SELECT"):
        return False
    forbidden = ("INSERT ", "UPDATE ", "DELETE ", "DROP ", "ALTER ", "TRUNCATE ", "CREATE ", "REPLACE ")
    return not any(word in upper for word in forbidden)


def execute_database_query(prompt: str) -> str:
    """
    Translates a natural-language question into a safe read-only SQL query,
    executes it against trademindAi, and formats the result as JSON.
    """
    try:
        db = _get_database()
        schema_info = db.get_table_info()
        dialect = db.dialect

        # ----------------------------------------------------
        # Step 1: Generate read-only SQL query from schema + few-shot examples
        # ----------------------------------------------------
        sql_gen_system = f"""
You are a read-only {dialect} SQL generator for TradeMind-AI.
Given the database schema and a user question, output ONLY a single valid, read-only SELECT query.

STRICT RULES:
- Output ONLY the raw SQL query (no markdown fences, no explanation).
- ONLY write SELECT queries. Never write INSERT, UPDATE, DELETE, DROP, or ALTER.
- Use exact table and column names from the schema below.

DATABASE SCHEMA:
{schema_info}

FEW-SHOT EXAMPLES:
User: How many products are present in my database?
SELECT COUNT(*) AS total_products FROM products;

User: Show all products and their stock quantities.
SELECT sku, product_name, category, stock_quantity, unit, unit_price_inr FROM products ORDER BY product_id ASC;

User: Which products are low on stock (less than 100 units)?
SELECT sku, product_name, stock_quantity, unit FROM products WHERE stock_quantity < 100 ORDER BY stock_quantity ASC;

User: What is the HS code and price of Basmati rice?
SELECT product_name, hs_code, stock_quantity, unit, unit_price_inr FROM products WHERE product_name LIKE '%Basmati%';

User: Which products are currently export ready?
SELECT sku, product_name, category, hs_code, stock_quantity FROM products WHERE export_ready = 1;
"""

        sql_response = llm.invoke([
            SystemMessage(content=sql_gen_system),
            HumanMessage(content=prompt),
        ])

        raw_sql = extract_clean_json(sql_response.content)
        sql_query = re.sub(r"^```(?:sql)?\s*|\s*```$", "", raw_sql.strip()).strip()

        if not _is_safe_select(sql_query):
            return json.dumps({
                "message": "Blocked unsafe or non-SELECT SQL query.",
                "records": [],
                "tables_queried": ["products"],
                "generated_sql": sql_query,
            }, ensure_ascii=False)

        # ----------------------------------------------------
        # Step 2: Execute the validated SELECT query
        # ----------------------------------------------------
        query_result = db.run(sql_query)

        # ----------------------------------------------------
        # Step 3: Format the SQL result into TradeMind JSON
        # ----------------------------------------------------
        format_system = """
You are a Database Analyst for TradeMind-AI.
Convert the SQL execution result into ONLY valid JSON matching this exact structure:
{
    "message": "Clear, direct natural-language answer to the user's question.",
    "records": [
        {"label": "Row or Metric Name", "value": "Value"}
    ],
    "tables_queried": ["products"],
    "generated_sql": "..."
}
"""

        formatted_response = llm.invoke([
            SystemMessage(content=format_system),
            HumanMessage(
                content=(
                    f"USER QUESTION: {prompt}\n"
                    f"EXECUTED SQL: {sql_query}\n"
                    f"RAW SQL RESULT: {query_result}"
                )
            ),
        ])

        parsed = json.loads(extract_clean_json(formatted_response.content))
        parsed["generated_sql"] = sql_query
        return json.dumps(parsed, ensure_ascii=False)

    except Exception as e:
        print(f"[DATABASE_AGENT] Error: {e}", file=sys.stderr)
        return json.dumps({
            "message": f"Database query failed: {str(e)}",
            "records": [],
            "tables_queried": [],
        }, ensure_ascii=False)