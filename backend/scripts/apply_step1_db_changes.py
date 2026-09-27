import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "travel_planner.db"
print("Using DB:", DB_PATH)
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Add role column if missing
cur.execute("PRAGMA table_info(users)")
cols = [r[1] for r in cur.fetchall()]
if 'role' not in cols:
    print('Adding role column to users')
    cur.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user' NOT NULL")
else:
    print('role column already present')

# Create prompt_versions
cur.execute('''
CREATE TABLE IF NOT EXISTS prompt_versions (
    id INTEGER PRIMARY KEY,
    version_label VARCHAR(100) NOT NULL,
    system_prompt_text TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME
)
''')
print('Ensured prompt_versions table')

# Create trip_generations
cur.execute('''
CREATE TABLE IF NOT EXISTS trip_generations (
    id INTEGER PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    prompt_version_id INTEGER,
    model_used VARCHAR(100),
    tokens_used INTEGER,
    cost_usd REAL DEFAULT 0.0,
    created_at DATETIME,
    FOREIGN KEY(trip_id) REFERENCES trips(id) ON DELETE CASCADE,
    FOREIGN KEY(prompt_version_id) REFERENCES prompt_versions(id) ON DELETE SET NULL
)
''')
print('Ensured trip_generations table')

# Promote user id=1 to admin if exists
cur.execute("SELECT id, email, role FROM users WHERE id = 1")
row = cur.fetchone()
if row:
    print('User 1 exists:', row)
    cur.execute("UPDATE users SET role = 'admin' WHERE id = 1")
    print('Promoted user 1 to admin')
else:
    print('User with id=1 not found; skipping promotion')

conn.commit()
conn.close()
print('DB changes applied')
