import os
import psycopg
from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    connection = psycopg.connect(os.environ["DATABASE_URL"])
    tables = [
        r[0]
        for r in connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
    ]
    print("tables:", tables)
