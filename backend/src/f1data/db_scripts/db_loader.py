import os

from dotenv import load_dotenv
from sqlmodel import Session, func, select

from f1data.db import get_engine
from f1data.models import tables

if __name__ == "__main__":
    load_dotenv()
    engine = get_engine(os.environ["DATABASE_URL"])

    print("=== Row counts ===")
    table_classes = {
        "season": tables.Season, "race": tables.Race, "session": tables.Session,
        "driver": tables.Driver, "constructor": tables.Constructor,
        "circuit": tables.Circuit, "status": tables.Status,
        "result": tables.Result, "stint": tables.Stint,
        "driver_number_map": tables.DriverNumberMap,
    }
    with Session(engine) as session:
        for name, model in table_classes.items():
            count = session.exec(select(func.count()).select_from(model)).one()
            print(f"{name:20} {count}")

        print("\n=== Season 2025 ===")
        statement = (
            select(
                tables.Result.position,
                tables.Driver.given_name,
                tables.Driver.family_name,
                tables.Constructor.name,
                tables.Status.label,
                tables.Result.points,
            )
            .join(tables.Driver, tables.Driver.driver_id == tables.Result.driver_id)
            .join(tables.Constructor,
                  tables.Constructor.constructor_id == tables.Result.constructor_id)
            .join(tables.Status, tables.Status.status_id == tables.Result.status_id)
            .join(tables.Session, tables.Session.session_id == tables.Result.session_id)
            .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
            .where(tables.Race.season_year == 2025)
            .order_by(tables.Race.round, tables.Result.position)
        )
        for position, given, family, constructor, status, points in session.exec(statement):
            driver = f"{given} {family}"
            print(f"{str(position):>3}  {driver:22} {constructor:14} {status:12} {points}")
