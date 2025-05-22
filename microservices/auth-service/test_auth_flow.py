import os
import time
import requests

BASE_URL = os.getenv("AUTH_BASE_URL", "http://localhost:8000")
USERNAME = os.getenv("TEST_USERNAME", "student1")
PASSWORD = os.getenv("TEST_PASSWORD", "password123")

def wait_for_service(url: str, timeout: int = 60):
    """Wait until the service at ``url`` responds with any status < 500."""
    expiry = time.time() + timeout
    while time.time() < expiry:
        try:
            r = requests.get(url)
            if r.status_code < 500:
                return True
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(2)
    raise RuntimeError(f"Service at {url} did not become ready within {timeout}s")

def get_token():
    resp = requests.post(
        f"{BASE_URL}/auth/login",
        data={"username": USERNAME, "password": PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=10,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "access_token" in data, "access_token missing in response"
    return data["access_token"]

def test_full_auth_flow():
    """End-to-end: login → obtain token → /users/me"""
    # Ensure service is up
    wait_for_service(f"{BASE_URL}/docs")

    token = get_token()

    me = requests.get(
        f"{BASE_URL}/users/me",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    assert me.status_code == 200, me.text
    body = me.json()
    assert body["username"] == USERNAME

def test_login_wrong_password():
    resp = requests.post(
        f"{BASE_URL}/auth/login",
        data={"username": USERNAME, "password": "badpass"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert resp.status_code == 401 