import os

from dotenv import load_dotenv

from f1data.db import connect

if __name__ == "__main__":
    load_dotenv()
    connection = connect(os.environ["DATABASE_URL"])
    tables = [
        r[0]
        for r in connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
    ]
    print("tables:", tables)
