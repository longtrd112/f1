import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    with open(
        Path(__file__).parent.parent.parent.joinpath("db", "schema.sql"),
        encoding="utf-8"
    ) as f:
        sql = f.read()
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute(sql)
    print("Schema loaded")
