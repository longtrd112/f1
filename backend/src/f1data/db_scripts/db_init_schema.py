import os

from dotenv import load_dotenv

from f1data.db import get_engine, init_schema

if __name__ == "__main__":
    load_dotenv()
    init_schema(get_engine(os.environ["DATABASE_URL"]))
    print("Tables created!")
