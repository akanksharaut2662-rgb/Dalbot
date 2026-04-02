import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv()

def get_connection():
    db_name = os.getenv("DB_NAME")
    if not db_name or not str(db_name).strip():
        raise ValueError(
            "DB_NAME is not set or is empty in .env. "
            "Set DB_NAME to your database name (e.g. CSC15308_4_DEVINT)."
        )
    host = os.getenv("DB_HOST")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")

    return mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=db_name,
    )
