
from pathlib import Path

from database.connection import get_connection


SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def initialise_database():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(schema) # This is the point at which the SQL statements from our file are sent to PostgreSQL for execution.

            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """)

            tables = cursor.fetchall()

    print("[SUCCESS] Database initialised.")

    print("\nAvailable tables:")

    for table in tables:
        print(f"  - {table['table_name']}")


if __name__ == "__main__":
    initialise_database()
