import os
import sys
import pymysql
from dotenv import load_dotenv

load_dotenv()

try:
    conn = pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "db-5308.cs.dal.ca"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "CSCI5308_4_DEVINT_USER"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "CSCI5308_4_DEVINT"),
        connect_timeout=10,
    )
    conn.ping()
    print("Connected.")
    conn.close()
except pymysql.err.OperationalError as e:
    print(f"MySQL: {e}")
    if "Access denied" in str(e):
        print("Fix: Get exact username and password from instructor. Server may also need to allow this user from your IP.")
    else:
        print("Fix: Start SSH tunnel in another terminal: ssh -L 3060:localhost:3306 student@csci5308-vm4.research.cs.dal.ca")
    sys.exit(1)
