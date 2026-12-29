from fastmcp import FastMCP
from sqlalchemy import create_engine, inspect, text
from dotenv import load_dotenv
import os

load_dotenv()

mcp = FastMCP("DataPilot-MySQL")

DATABASE_URL = os.getenv("ANALYTICS_DATABASE_URL")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)


@mcp.tool()
def get_database_schema() -> dict:
    """Retrieve database tables and their columns."""

    inspector = inspect(engine)

    schema = {}

    for table in inspector.get_table_names():

        schema[table] = [
            {
                "column": col["name"],
                "type": str(col["type"])
            }
            for col in inspector.get_columns(table)
        ]

    return schema


@mcp.tool()
def execute_readonly_sql(query: str) -> dict:
    """Execute a validated read-only SQL query."""

    import sqlglot
    from sqlglot import exp

    try:
        statements = sqlglot.parse(query, read="mysql")

        if len(statements) != 1:
            return {"error": "Only one SQL statement allowed"}

        statement = statements[0]

        if not isinstance(statement, exp.Select):
            return {"error": "Only SELECT queries allowed"}

        forbidden = (
            exp.Insert,
            exp.Update,
            exp.Delete,
            exp.Drop,
            exp.Alter,
            exp.Create,
            exp.Command
        )

        if any(
            next(statement.find_all(node), None) is not None
            for node in forbidden
        ):
            return {"error": "Unsafe SQL operation"}

        if not statement.args.get("limit"):
            statement = statement.limit(100)

        safe_query = statement.sql(dialect="mysql")

        with engine.connect() as connection:

            result = connection.execute(text(safe_query))

            rows = [
                dict(row)
                for row in result.mappings().fetchmany(100)
            ]

        return {
            "success": True,
            "row_count": len(rows),
            "data": rows
        }

    except Exception:
        return {"error": "SQL execution or validation failed"}


if __name__ == "__main__":
    mcp.run()