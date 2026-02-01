import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

dbname = os.getenv('DB_NAME')
user = os.getenv('DB_USER')
password = os.getenv('DB_PASSWORD')
host = os.getenv('DB_HOST')
port = os.getenv('DB_PORT')

try:
    print(f"Connecting to database '{dbname}' as user '{user}'...")
    conn = psycopg2.connect(
        dbname=dbname,
        user=user,
        password=password,
        host=host,
        port=port
    )
    conn.autocommit = True # Required to drop schema

    with conn.cursor() as cursor:
        print("Dropping schema 'public'...")
        cursor.execute("DROP SCHEMA public CASCADE;")
        print("Recreating schema 'public'...")
        cursor.execute("CREATE SCHEMA public;")
        print("Database schema reset successfully.")

    conn.close()
except Exception as e:
    print(f"Error resetting database: {e}")
