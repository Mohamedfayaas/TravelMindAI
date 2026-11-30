from pathlib import Path
import sqlite3


db_path = Path(__file__).resolve().parent / "backend" / "travel_planner.db"
print(f"Using DB: {db_path}")

if not db_path.exists():
    print("Database file not found")
else:
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, email, role FROM users WHERE email LIKE 'admincheck%'")
        rows = cur.fetchall()
        print(rows)
