"""Accounts for the hosted app. Works on either database through its execute(sql, args) method."""
import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hmac import compare_digest
from threading import BoundedSemaphore

from .people import now

SESSION_DAYS = 60
_COST = {"n": 2**14, "r": 8, "p": 5}  # OWASP's scrypt setting that needs only 16 MB, for small servers
_two_at_a_time = BoundedSemaphore(2)
_LETTERS = "ABCDEFGHJKMNPQRSTVWXYZ23456789"  # none that look alike


@dataclass(frozen=True)
class Account:
    id: str
    username: str


def _scrypt(password: str, salt: bytes) -> bytes:
    with _two_at_a_time:
        return hashlib.scrypt(password.encode(), salt=salt, **_COST)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{_scrypt(password, salt).hex()}"


def _matches(password: str, stored: str) -> bool:
    salt, digest = stored.split(":")
    return compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), digest)


def _digest(secret: str) -> str:
    """For long random secrets, which cannot be guessed, a fast hash is enough."""
    return hashlib.sha256(secret.encode()).hexdigest()


def _plain_code(code: str) -> str:
    return "".join(c for c in code.upper() if c.isalnum())


def _new_code() -> str:
    letters = "".join(secrets.choice(_LETTERS) for _ in range(20))
    return "-".join(letters[i:i + 5] for i in range(0, 20, 5))


_NOBODY = hash_password(secrets.token_hex())  # checked for unknown names, so they take as long as known ones


class Accounts:
    def __init__(self, database):
        self._run = database.execute

    def create(self, username: str, password: str) -> tuple[Account, str] | None:
        """The account and its recovery code, or None if the name is taken."""
        code, account = _new_code(), Account(uuid.uuid4().hex, username)
        made = self._run("INSERT INTO jyotish.accounts (id, username, password_hash, recovery_hash, created_at) "
                         "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (username) DO NOTHING RETURNING id",
                         (account.id, username, hash_password(password), _digest(_plain_code(code)), now()))
        return (account, code) if made else None

    def find(self, username: str) -> Account | None:
        rows = self._run("SELECT id, username FROM jyotish.accounts WHERE username = %s", (username.strip().lower(),))
        return Account(*rows[0]) if rows else None

    def check(self, username: str, password: str) -> Account | None:
        rows = self._run("SELECT id, username, password_hash FROM jyotish.accounts WHERE username = %s", (username,))
        right = _matches(password, rows[0][2] if rows else _NOBODY)
        return Account(*rows[0][:2]) if rows and right else None

    def recover(self, username: str, code: str, password: str) -> tuple[Account, str] | None:
        """Sets a new password, signs out everywhere and replaces the used code. The WHERE clause lets a code work once."""
        fresh = _new_code()
        rows = self._run("UPDATE jyotish.accounts SET password_hash = %s, recovery_hash = %s "
                         "WHERE username = %s AND recovery_hash = %s RETURNING id, username",
                         (hash_password(password), _digest(_plain_code(fresh)), username, _digest(_plain_code(code))))
        if not rows:
            return None
        self.sign_out_everywhere(rows[0][0])
        return Account(*rows[0]), fresh

    def set_password(self, account: Account, password: str) -> None:
        self._run("UPDATE jyotish.accounts SET password_hash = %s WHERE id = %s", (hash_password(password), account.id))
        self.sign_out_everywhere(account.id)

    def delete(self, account: Account) -> None:
        """Removes the account with everything saved in it."""
        self._run("DELETE FROM jyotish.people WHERE owner = %s", (account.id,))
        self.sign_out_everywhere(account.id)
        self._run("DELETE FROM jyotish.accounts WHERE id = %s", (account.id,))

    def sign_in(self, account: Account) -> str:
        token = secrets.token_urlsafe(32)
        self._run("DELETE FROM jyotish.sessions WHERE expires_at < %s", (now(),))
        until = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
        self._run("INSERT INTO jyotish.sessions (token_hash, account_id, expires_at) VALUES (%s, %s, %s)",
                  (_digest(token), account.id, until.isoformat(timespec="seconds")))
        return token

    def signed_in(self, token: str) -> Account | None:
        rows = self._run("SELECT a.id, a.username FROM jyotish.sessions s JOIN jyotish.accounts a ON a.id = s.account_id "
                         "WHERE s.token_hash = %s AND s.expires_at > %s", (_digest(token), now()))
        return Account(*rows[0]) if rows else None

    def sign_out(self, token: str) -> None:
        self._run("DELETE FROM jyotish.sessions WHERE token_hash = %s", (_digest(token),))

    def sign_out_everywhere(self, account_id: str) -> None:
        self._run("DELETE FROM jyotish.sessions WHERE account_id = %s", (account_id,))
