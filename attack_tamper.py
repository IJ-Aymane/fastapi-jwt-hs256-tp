"""Démonstration de falsification d'un payload JWT."""

import base64
import json

import requests


BASE_URL = "http://127.0.0.1:8000"


def base64url_decode(value: str) -> dict:
    padding = "=" * (-len(value) % 4)
    return json.loads(base64.urlsafe_b64decode(value + padding).decode("utf-8"))


def base64url_encode(value: dict) -> str:
    data = json.dumps(value, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def main() -> None:
    login = requests.post(
        f"{BASE_URL}/login",
        json={"username": "bob", "password": "bob123"},
        timeout=5,
    )
    login.raise_for_status()
    token = login.json()["access_token"]

    header_text, payload_text, signature = token.split(".")
    header = base64url_decode(header_text)
    payload = base64url_decode(payload_text)

    print("Header décodé :", json.dumps(header, ensure_ascii=False))
    print("Payload décodé :", json.dumps(payload, ensure_ascii=False))

    payload["role"] = "admin"
    tampered_token = f"{header_text}.{base64url_encode(payload)}.{signature}"

    response = requests.get(
        f"{BASE_URL}/reports",
        headers={"Authorization": f"Bearer {tampered_token}"},
        timeout=5,
    )
    print(f"/reports avec token falsifié → status={response.status_code}")
    print(response.json())

    print("Modifier le payload invalide la signature ; si l'attaquant vole SECRET, il peut forger n'importe quel token.")

    if response.status_code != 401 or response.json().get("detail") != "Invalid token":
        raise SystemExit("Échec attendu : 401 Invalid token")


if __name__ == "__main__":
    main()
