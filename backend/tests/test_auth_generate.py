import asyncio
import httpx

BASE = "http://127.0.0.1:8000/api"
EMAIL = "testuser@example.com"
PASSWORD = "TestPassword123!"

async def signup_and_generate():
    async with httpx.AsyncClient(timeout=120.0) as client:
        signup_resp = await client.post(
            f"{BASE}/auth/signup",
            json={"email": EMAIL, "password": PASSWORD},
        )
        print("signup status", signup_resp.status_code)
        print(signup_resp.text[:400])

        if signup_resp.status_code == 201:
            token = signup_resp.json().get("access_token")
        elif signup_resp.status_code == 409:
            login_resp = await client.post(
                f"{BASE}/auth/login",
                json={"email": EMAIL, "password": PASSWORD},
            )
            print("login status", login_resp.status_code)
            print(login_resp.text[:400])
            if login_resp.status_code != 200:
                return
            token = login_resp.json().get("access_token")
        else:
            return

        print("token present", bool(token))

        headers = {"Authorization": f"Bearer {token}"}
        payload = {
            "destination": "Paris",
            "start_date": "2025-09-01",
            "end_date": "2025-09-03",
            "budget": 1200,
            "interests": ["culture", "food", "sightseeing"],
            "travelers": 2,
        }
        gen_resp = await client.post(
            f"{BASE}/trips/generate",
            json=payload,
            headers=headers,
        )
        print("generate status", gen_resp.status_code)
        print(gen_resp.text[:1200])

asyncio.run(signup_and_generate())
