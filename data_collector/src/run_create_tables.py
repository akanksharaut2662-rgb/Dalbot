"""
Run database/create_tables.sql using the same MySQL credentials as load_to_db.
Use this if you cannot run the mysql CLI (e.g. no mysql client installed).

Run from project root:  python -m data-collector.src.run_create_tables
Or from data-collector:  python -m src.run_create_tables
Or from data-collector/src:  python run_create_tables.py
"""
import os
import sys
from pathlib import Path

_src_dir = Path(__file__).resolve().parent
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

from dotenv import load_dotenv
import pymysql

# Load .env same as load_to_db
def _load_env():
    load_dotenv()
    _src = os.path.abspath(__file__)
    _data_collector = os.path.dirname(os.path.dirname(_src))
    _project_root = os.path.dirname(_data_collector)
    load_dotenv(os.path.join(_project_root, ".env"))
    load_dotenv(os.path.join(_data_collector, ".env"))

_load_env()

def _env_int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, str(default)))
    except (TypeError, ValueError):
        return default

def get_connection():
    if not os.environ.get("MYSQL_PASSWORD"):
        print("MYSQL_PASSWORD is not set. Set it in .env (project root or data-collector/).")
        sys.exit(1)
    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "db-5308.cs.dal.ca"),
        port=_env_int("MYSQL_PORT", 3306),
        user=os.environ.get("MYSQL_USER", "CSCI5308_4_DEVINT_USER"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "CSCI5308_4_DEVINT"),
        connect_timeout=_env_int("MYSQL_CONNECT_TIMEOUT", 10),
        charset="utf8mb4",
    )

def main():
    project_root = _src_dir.parent.parent
    sql_path = project_root / "database" / "create_tables.sql"
    if not sql_path.exists():
        print(f"SQL file not found: {sql_path}")
        sys.exit(1)
    sql_text = sql_path.read_text(encoding="utf-8")
    # Split into statements; keep only lines that are not comments and join into statements
    statements = []
    current = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
    if current:
        stmt = "\n".join(current).strip()
        if stmt:
            statements.append(stmt)
    if not statements:
        print("No CREATE TABLE statements found in SQL file.")
        sys.exit(1)
    print(f"Creating tables from {sql_path} ...")
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            for stmt in statements:
                cursor.execute(stmt)
        conn.commit()
        print("Tables created: WEBSITE_PAGE, SCRAPED_CONTENT, PAGE_LINK, PAGE_CONTACT.")
    except pymysql.err.OperationalError as e:
        print(f"MySQL error: {e}")
        if "Access denied" in str(e):
            print("Fix: Set MYSQL_PASSWORD in .env (project root or data-collector/)")
        sys.exit(1)
    except pymysql.err.ProgrammingError as e:
        print(f"MySQL error: {e}")
        sys.exit(1)
    finally:
        if conn and conn.open:
            conn.close()

if __name__ == "__main__":
    main()
