"""API pédagogique JWT HS256 avec deux utilisateurs en mémoire."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import FastAPI, Header, HTTPException
from jwt import ExpiredSignatureError, InvalidTokenError
from pydantic import BaseModel


# En production : conserver ce secret dans une variable d'environnement ou un gestionnaire de secrets.
SECRET = os.environ.get("JWT_SECRET", "cle_secrete_tp_jwt")
ALGORITHM = "HS256"

# En production : stocker des mots de passe hachés avec Argon2 ou bcrypt, jamais en clair.
USERS = {
    "alice": {"password": "alice123", "role": "analyst"},
    "bob": {"password": "bob123", "role": "viewer"},
}

# Durée de vie par défaut : 10 minutes. Elle peut être réduite à 10 secondes pour les tests.
DEFAULT_TOKEN_LIFETIME_SECONDS = 10 * 60

app = FastAPI(title="TP – Sécuriser l'accès à une API avec JWT HS256")


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    role: str = "viewer"


def create_token(username: str, role: str, expires_seconds: int = DEFAULT_TOKEN_LIFETIME_SECONDS) -> str:
    """Crée un JWT signé avec le sujet, le rôle et une date d'expiration."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(seconds=expires_seconds),
    }
    return jwt.encode(payload, SECRET, algorithm=ALGORITHM)


def verify_token(authorization: str | None) -> dict:
    """Vérifie la présence du Bearer token, sa signature et son expiration."""
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    token = authorization[len("Bearer "):]
    if not token:
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    try:
        return jwt.decode(token, SECRET, algorithms=[ALGORITHM])
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired") from None
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token") from None


@app.post("/login")
def login(data: LoginRequest):
    user = USERS.get(data.username)
    if user is None or data.password != user["password"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_token(data.username, user["role"])
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/register", status_code=201)
def register(data: RegisterRequest):
    username = data.username.strip()
    password = data.password
    role = data.role.strip().lower()

    if len(username) < 3:
        raise HTTPException(status_code=422, detail="Username must contain at least 3 characters")
    if len(password) < 6:
        raise HTTPException(status_code=422, detail="Password must contain at least 6 characters")
    if role not in ["viewer", "analyst"]:
        raise HTTPException(status_code=422, detail="Role must be viewer or analyst")
    if username in USERS:
        raise HTTPException(status_code=409, detail="Username already exists")

    USERS[username] = {"password": password, "role": role}
    return {
        "message": "User registered successfully",
        "username": username,
        "role": role,
    }


@app.get("/profile")
def profile(Authorization: str | None = Header(default=None)):
    payload = verify_token(Authorization)
    return {"user": payload.get("sub"), "role": payload.get("role")}


@app.get("/reports")
def reports(Authorization: str | None = Header(default=None)):
    payload = verify_token(Authorization)
    role = payload.get("role")
    if role not in ["analyst", "admin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    return {
        "report": "Rapport mensuel confidentiel",
        "requested_by": payload.get("sub"),
    }
