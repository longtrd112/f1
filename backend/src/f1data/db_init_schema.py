import os
import psycopg
from pathlib import Path

from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    with open(Path(__file__).parent.parent.parent.joinpath("db", "schema.sql"), "r", encoding="utf-8") as f:
        sql = f.read()
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute(sql)
    print("Schema loaded")
