"""Módulo de autenticación con registro en JSON y tokens JWT."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any

import jwt
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
USERS_FILE = DATA_DIR / "users.json"
CHATS_FILE = DATA_DIR / "chats.json"

JWT_ALGORITHM = "HS256"
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(32)
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

_file_lock = Lock()
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")


def _ensure_storage() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not USERS_FILE.exists():
        USERS_FILE.write_text(json.dumps({"users": []}, indent=2, ensure_ascii=False), encoding="utf-8")
    if not CHATS_FILE.exists():
        CHATS_FILE.write_text(json.dumps({"chats": {}}, indent=2, ensure_ascii=False), encoding="utf-8")


def _load_users_data() -> dict[str, Any]:
    _ensure_storage()
    try:
        raw = USERS_FILE.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("users"), list):
            return {"users": []}
        return data
    except (json.JSONDecodeError, OSError):
        return {"users": []}


def _save_users_data(data: dict[str, Any]) -> None:
    _ensure_storage()
    tmp_file = USERS_FILE.with_suffix(".tmp")
    tmp_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_file.replace(USERS_FILE)


def _hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt_hex = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        200_000,
    )
    return salt_hex, derived.hex()


def _verify_password(password: str, salt_hex: str, expected_hash: str) -> bool:
    _, candidate_hash = _hash_password(password, salt=salt_hex)
    return hmac.compare_digest(candidate_hash, expected_hash)


def create_access_token(user: dict[str, Any]) -> str:
    """Genera un JWT firmado para el usuario autenticado."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user["username"],
        "email": user["email"],
        "name": user.get("name") or user["username"],
        "iat": now,
        "exp": now + timedelta(hours=JWT_EXPIRE_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_access_token(token: str | None) -> tuple[bool, dict[str, Any] | str]:
    """Valida un JWT y devuelve (True, payload) o (False, mensaje_error)."""
    if not token or not isinstance(token, str):
        return False, "Sesión no iniciada."
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return True, payload
    except jwt.ExpiredSignatureError:
        return False, "Tu sesión JWT ha expirado. Inicia sesión nuevamente."
    except jwt.InvalidTokenError:
        return False, "Token JWT inválido. Inicia sesión nuevamente."


def register_user(
    username: str,
    email: str,
    password: str,
    confirm_password: str,
    full_name: str = "",
) -> tuple[bool, str, str | None, dict[str, Any] | None]:
    """Registra un usuario en data/users.json y retorna un JWT listo para usar."""
    username = (username or "").strip()
    email = (email or "").strip().lower()
    full_name = (full_name or "").strip()

    if not username or not email or not password:
        return False, "Completa usuario, correo electrónico y contraseña.", None, None
    if not _USERNAME_RE.match(username):
        return (
            False,
            "El usuario debe tener entre 3 y 30 caracteres (letras, números, '.', '_' o '-').",
            None,
            None,
        )
    if not _EMAIL_RE.match(email):
        return False, "Ingresa un correo electrónico válido.", None, None
    if len(password) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres.", None, None
    if password != confirm_password:
        return False, "Las contraseñas no coinciden.", None, None

    with _file_lock:
        data = _load_users_data()
        for existing in data["users"]:
            if existing["username"].lower() == username.lower():
                return False, "Ese nombre de usuario ya está registrado.", None, None
            if existing["email"].lower() == email:
                return False, "Ese correo electrónico ya está registrado.", None, None

        salt_hex, password_hash = _hash_password(password)
        new_user = {
            "id": secrets.token_hex(8),
            "username": username,
            "name": full_name or username,
            "email": email,
            "salt": salt_hex,
            "password_hash": password_hash,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        data["users"].append(new_user)
        _save_users_data(data)

    token = create_access_token(new_user)
    public_user = {
        "username": new_user["username"],
        "name": new_user["name"],
        "email": new_user["email"],
    }
    return True, f"Cuenta creada correctamente. Bienvenido, {public_user['name']}.", token, public_user


def authenticate_user(
    identifier: str,
    password: str,
) -> tuple[bool, str, str | None, dict[str, Any] | None]:
    """Autentica por nombre de usuario o correo y retorna un JWT."""
    identifier = (identifier or "").strip()
    if not identifier or not password:
        return False, "Ingresa tu usuario/correo y contraseña.", None, None

    with _file_lock:
        data = _load_users_data()
        user = None
        for candidate in data["users"]:
            if (
                candidate["username"].lower() == identifier.lower()
                or candidate["email"].lower() == identifier.lower()
            ):
                user = candidate
                break

    if not user or not _verify_password(password, user["salt"], user["password_hash"]):
        return False, "Credenciales incorrectas. Verifica tu usuario/correo y contraseña.", None, None

    token = create_access_token(user)
    public_user = {
        "username": user["username"],
        "name": user.get("name") or user["username"],
        "email": user["email"],
    }
    return True, f"Sesión iniciada como {public_user['name']}.", token, public_user


def load_user_chat_history(username: str) -> list[dict[str, str]]:
    """Carga el historial de chat guardado para un usuario."""
    with _file_lock:
        _ensure_storage()
        try:
            data = json.loads(CHATS_FILE.read_text(encoding="utf-8"))
            history = data.get("chats", {}).get(username, [])
            if isinstance(history, list):
                return [
                    {"role": str(m.get("role", "user")), "content": str(m.get("content", ""))}
                    for m in history
                    if isinstance(m, dict) and "role" in m and "content" in m
                ]
        except (json.JSONDecodeError, OSError):
            pass
    return []


def save_user_chat_history(username: str, history: list[dict[str, str]]) -> None:
    """Guarda el historial de chat de un usuario en data/chats.json."""
    with _file_lock:
        _ensure_storage()
        try:
            data = json.loads(CHATS_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("chats"), dict):
                data = {"chats": {}}
        except (json.JSONDecodeError, OSError):
            data = {"chats": {}}

        sanitized = [
            {"role": str(m.get("role", "user")), "content": str(m.get("content", ""))}
            for m in history
            if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        ]
        data["chats"][username] = sanitized
        tmp_file = CHATS_FILE.with_suffix(".tmp")
        tmp_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp_file.replace(CHATS_FILE)
