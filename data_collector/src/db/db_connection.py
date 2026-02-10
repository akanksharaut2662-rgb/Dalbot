import mysql.connector

DB_CONFIG = {
    "host": "db-5308.cs.dal.ca",
    "user": "CSCI5308_4_DEVINT_USER",
    "password": "HeeNgahX5o",
    "database": "CSCI5308_4_DEVINT"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)
