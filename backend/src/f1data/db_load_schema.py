import os
import psycopg
from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    sql = open("../db/schema.sql", encoding="utf-8").read()
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute(sql)
    print("Schema loaded")
