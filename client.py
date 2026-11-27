"""Client HTTP de démonstration pour le TP JWT."""

import requests

BASE_URL = "http://127.0.0.1:8000"


def login(username: str, password: str) -> tuple[int, dict]:
    response = requests.post(
        f"{BASE_URL}/login",
        json={"username": username, "password": password},
        timeout=5,
    )
    print(f"Login {username} → status={response.status_code}")
    print(response.json())
    return response.status_code, response.json()


def call_route(token: str, route: str) -> tuple[int, dict]:
    response = requests.get(
        f"{BASE_URL}{route}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=5,
    )
    print(f"{route} → status={response.status_code}")
    print(response.json())
    return response.status_code, response.json()


def main() -> None:
    print("=== Alice ===")
    status, alice_login = login("alice", "alice123")
    if status == 200:
        alice_token = alice_login["access_token"]
        call_route(alice_token, "/profile")
        call_route(alice_token, "/reports")

    print("=== Bob ===")
    status, bob_login = login("bob", "bob123")
    if status == 200:
        bob_token = bob_login["access_token"]
        call_route(bob_token, "/profile")
        call_route(bob_token, "/reports")


if __name__ == "__main__":
    main()
