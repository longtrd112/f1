import os

from dotenv import load_dotenv
from sqlalchemy import inspect

from f1data.db import get_engine

if __name__ == "__main__":
    load_dotenv()
    engine = get_engine(os.environ["DATABASE_URL"])
    tables = inspect(engine).get_table_names(schema="public")
    print(f"Public tables:\n{tables}")
