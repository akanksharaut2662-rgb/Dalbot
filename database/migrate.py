import os
from connection import get_connection

MIGRATIONS_DIR = "./database/create_tables.sql"


def run_migrations():
    conn = get_connection()
    cursor = conn.cursor()

    with open(MIGRATIONS_DIR, "r") as f:
        sql = f.read()
        for stmt in sql.split(";"):
            if stmt.strip():
                cursor.execute(stmt)

    conn.commit()
    cursor.close()
    conn.close()
    print("All migrations applied successfully")


if __name__ == "__main__":
    run_migrations()