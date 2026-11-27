"""Test script de l'expiration d'un JWT après 10 secondes."""

import time

import requests

from server import create_token


BASE_URL = "http://127.0.0.1:8000"


def main() -> None:
    token = create_token("alice", "analyst", expires_seconds=10)
    print("Jeton expirant dans 10 secondes créé.")
    time.sleep(11)

    response = requests.get(
        f"{BASE_URL}/profile",
        headers={"Authorization": f"Bearer {token}"},
        timeout=5,
    )
    print(f"/profile après expiration → status={response.status_code}")
    print(response.json())

    if response.status_code != 401 or response.json().get("detail") != "Token expired":
        raise SystemExit("Échec attendu : 401 Token expired")


if __name__ == "__main__":
    main()
