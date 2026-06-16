"""
Drop and recreate the entire `public` schema, then rebuild tables from models.
"""
import os

from dotenv import load_dotenv
from sqlmodel import Session, text

from f1data.db import get_engine, init_schema

if __name__ == "__main__":
    load_dotenv()
    engine = get_engine(os.environ["DATABASE_URL"])
    with Session(engine) as session:
        session.exec(text("DROP SCHEMA public CASCADE"))
        session.exec(text("CREATE SCHEMA public"))
        session.commit()
    print("Schema dropped and recreated.")

    # Rebuild all tables from the SQLModel metadata.
    init_schema(engine)
    print("Tables recreated from models.")
