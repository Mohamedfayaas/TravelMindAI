import httpx
import uuid
import time

BASE = 'http://127.0.0.1:8000/api'
email = f"test+{uuid.uuid4().hex[:8]}@example.com"
password = "TestPass123!"

print('Using test account:', email)

client = httpx.Client(timeout=120.0)
try:
    # Signup
    resp = client.post(f"{BASE}/auth/signup", json={"email": email, "password": password})
    print('signup status:', resp.status_code)
    print(resp.text[:1000])
    if resp.status_code not in (200,201):
        # If signup failed because user exists, try login
        print('Signup did not return 200/201; attempting login')
        resp = client.post(f"{BASE}/auth/login", json={"email": email, "password": password})
    else:
        # If signup returns token format, continue
        pass

    data = resp.json()
    token = data.get('access_token') or data.get('token') or (data.get('access_token') if isinstance(data, dict) else None)
    if not token:
        print('No token returned; full response:')
        print(resp.text)
        raise SystemExit(1)

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # Call generate
    payload = {
        "destination": "Goa",
        "start_date": "2026-08-01",
        "end_date": "2026-08-03",
        "budget": 1200,
        "interests": ["Relaxation", "Food"],
        "travelers": 2
    }
    print('Calling generate... this may take some time')
    gen = client.post(f"{BASE}/trips/generate", json=payload, headers=headers, timeout=180)
    print('\nGenerate status:', gen.status_code)
    text = gen.text
    print(text[:4000])

except Exception as e:
    print('Exception during test run:', repr(e))
finally:
    try:
        client.close()
    except Exception:
        pass
