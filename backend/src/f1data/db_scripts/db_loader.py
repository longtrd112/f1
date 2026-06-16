import os

from dotenv import load_dotenv

from f1data.db import connect

if __name__ == "__main__":
    load_dotenv()
    connection = connect(os.environ["DATABASE_URL"])

    print("=== Row counts ===")
    for _typ in [
        "season", "race", "session", "driver", "constructor",
        "circuit", "status", "result", "stint", "driver_number_map"
    ]:
        n = connection.execute(f"SELECT COUNT(*) FROM {_typ}").fetchone()[0]
        print(f"{_typ:20} {n}")

    print("\n=== Season 2025 ===")
    rows = connection.execute("""
        SELECT r.position, d.given_name || ' ' || d.family_name AS driver,
            c.name AS constructor, s.label AS status, r.points
        FROM result r
        JOIN driver d       ON d.driver_id = r.driver_id
        JOIN constructor c  ON c.constructor_id = r.constructor_id
        JOIN status s       ON s.status_id = r.status_id
        JOIN session sess   ON sess.session_id = r.session_id
        JOIN race ra        ON ra.race_id = sess.race_id
        WHERE ra.season_year = 2025
        ORDER BY ra.round NULLS LAST
    """).fetchall()
    for row in rows:
        pos, driver, constructor, status, points = row
        print(f"{str(pos):>3}  {driver:22} {constructor:14} {status:12} {points}")
