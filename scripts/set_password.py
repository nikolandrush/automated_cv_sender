"""Set or rotate the single-user password stored in .env.

Run from the project root:

    python scripts/set_password.py

The script prompts for the password (never accepts it on the command line, so it
does not end up in shell history), writes a PBKDF2 hash into .env, and tightens
the file permissions to 0600.
"""

from __future__ import annotations

import getpass
import os
import secrets
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"


def _read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    if not ENV_PATH.exists():
        return values
    for line in ENV_PATH.read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _write_env(updates: dict[str, str]) -> None:
    lines = ENV_PATH.read_text().splitlines() if ENV_PATH.exists() else []
    seen: set[str] = set()
    result: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in updates:
                result.append(f"{key}={updates[key]}")
                seen.add(key)
                continue
        result.append(line)
    for key, value in updates.items():
        if key not in seen:
            result.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(result) + "\n")
    os.chmod(ENV_PATH, 0o600)


def main() -> int:
    sys.path.insert(0, str(PROJECT_ROOT))
    from app.auth import hash_password

    password = getpass.getpass("New password: ")
    confirmation = getpass.getpass("Repeat password: ")
    if not password:
        print("Password must not be empty.", file=sys.stderr)
        return 1
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 1

    current = _read_env()
    updates = {"AUTH_PASSWORD_HASH": hash_password(password)}
    secret = current.get("AUTH_SESSION_SECRET", "")
    if not secret or secret.startswith("replace-with-"):
        updates["AUTH_SESSION_SECRET"] = secrets.token_urlsafe(48)
    if not current.get("AUTH_USERNAME") or current.get("AUTH_USERNAME") == "you@example.com":
        username = input("Login email: ").strip()
        if not username:
            print("AUTH_USERNAME is required.", file=sys.stderr)
            return 1
        updates["AUTH_USERNAME"] = username

    _write_env(updates)
    print(f"Updated {ENV_PATH} (mode 0600). Restart the app to apply the new password.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
