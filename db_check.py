import sqlite3

conn = sqlite3.connect(r'C:\Users\USER\OneDrive\Desktop\pro-3\backend\travel_planner.db')
cur = conn.cursor()
cur.execute("SELECT id, email, role FROM users WHERE email LIKE 'admincheck%'")
rows = cur.fetchall()
print(rows)
conn.close()
