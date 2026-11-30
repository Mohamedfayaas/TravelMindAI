import sqlite3
import json
import urllib.request
import urllib.error

import uuid
from pathlib import Path

base = 'http://127.0.0.1:8000/api'
email = f"admincheck-{uuid.uuid4().hex[:8]}@example.com"

try:
    data = json.dumps({'email': email, 'password': 'pass123'}).encode('utf-8')
    req = urllib.request.Request(base + '/auth/signup', data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        token = json.loads(resp.read())['access_token']
    print('TOKEN_OK')

    db_path = Path(__file__).resolve().parent / "backend" / "travel_planner.db"
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE users SET role='admin' WHERE email=?", (email,))
        conn.commit()

    req = urllib.request.Request(base + '/admin/cost-dashboard', headers={'Authorization': f'Bearer {token}'})
    with urllib.request.urlopen(req) as resp:
        print('STATUS', resp.status)
        print(resp.read().decode())

except urllib.error.HTTPError as e:
    body = e.read().decode(errors='replace')
    print('HTTP_ERROR', e.code, body)
except Exception:
    import traceback
    traceback.print_exc()
