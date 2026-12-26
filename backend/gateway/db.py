from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Any

from . import config


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().isoformat()


def _connect() -> sqlite3.Connection:
    config.ensure_directories()
    connection = sqlite3.connect(config.DB_PATH, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                profile_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_login_at TEXT
            );
            CREATE TABLE IF NOT EXISTS account_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                user_agent TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_account_sessions_user
                ON account_sessions(user_id, revoked_at, expires_at);
            CREATE TABLE IF NOT EXISTS identity_links (
                issuer TEXT NOT NULL,
                subject TEXT NOT NULL,
                user_id TEXT NOT NULL UNIQUE,
                linked_at TEXT NOT NULL,
                email_at_link TEXT,
                PRIMARY KEY (issuer, subject),
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_identity_links_user
                ON identity_links(user_id);
            CREATE TABLE IF NOT EXISTS oidc_login_tickets (
                ticket_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                consumed_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_oidc_login_tickets_expiry
                ON oidc_login_tickets(expires_at, consumed_at);
            CREATE TABLE IF NOT EXISTS desktop_auth_codes (
                code_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                account_session_hash TEXT NOT NULL,
                return_uri TEXT NOT NULL,
                state_hash TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                consumed_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_desktop_auth_codes_expiry
                ON desktop_auth_codes(expires_at, consumed_at);
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                event TEXT NOT NULL,
                created_at TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE TABLE IF NOT EXISTS devices (
                device_id TEXT PRIMARY KEY,
                user_id TEXT,
                device_name TEXT NOT NULL,
                platform TEXT NOT NULL,
                public_key_json TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                approved_at TEXT,
                revoked_at TEXT
            );
            CREATE TABLE IF NOT EXISTS pairing_requests (
                request_id TEXT PRIMARY KEY,
                user_id TEXT,
                device_id TEXT NOT NULL,
                device_name TEXT NOT NULL,
                platform TEXT NOT NULL,
                public_key_json TEXT NOT NULL,
                client_nonce TEXT NOT NULL,
                ip_address TEXT,
                challenge TEXT NOT NULL,
                status TEXT NOT NULL,
                trusted_device INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(device_id) REFERENCES devices(device_id)
            );
            CREATE INDEX IF NOT EXISTS idx_pairing_status ON pairing_requests(status, expires_at);
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                FOREIGN KEY(device_id) REFERENCES devices(device_id)
            );
            CREATE TABLE IF NOT EXISTS connection_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT,
                event TEXT NOT NULL,
                ip_address TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS usage_windows (
                window_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                window_kind TEXT NOT NULL CHECK (window_kind IN ('five_hour', 'weekly')),
                starts_at TEXT NOT NULL,
                ends_at TEXT NOT NULL,
                used_tokens INTEGER NOT NULL DEFAULT 0 CHECK (used_tokens >= 0),
                estimated_tokens INTEGER NOT NULL DEFAULT 0 CHECK (estimated_tokens >= 0),
                reserved_tokens INTEGER NOT NULL DEFAULT 0 CHECK (reserved_tokens >= 0),
                is_current INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0, 1)),
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_usage_current_window
                ON usage_windows(user_id, window_kind) WHERE is_current = 1;
            CREATE TABLE IF NOT EXISTS usage_reservations (
                reservation_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                five_hour_window_id INTEGER NOT NULL,
                weekly_window_id INTEGER NOT NULL,
                reserved_tokens INTEGER NOT NULL CHECK (reserved_tokens > 0),
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'reserved'
                    CHECK (status IN ('reserved', 'settled', 'released', 'expired')),
                FOREIGN KEY(user_id) REFERENCES users(user_id),
                FOREIGN KEY(five_hour_window_id) REFERENCES usage_windows(window_id),
                FOREIGN KEY(weekly_window_id) REFERENCES usage_windows(window_id)
            );
            CREATE INDEX IF NOT EXISTS idx_usage_reservations_active
                ON usage_reservations(user_id, status, expires_at);
            """
        )
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(devices)").fetchall()
        }
        if "user_id" not in columns:
            connection.execute("ALTER TABLE devices ADD COLUMN user_id TEXT")
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(pairing_requests)").fetchall()
        }
        if "user_id" not in columns:
            connection.execute("ALTER TABLE pairing_requests ADD COLUMN user_id TEXT")
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(users)").fetchall()
        }
        if "profile_json" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN profile_json TEXT NOT NULL DEFAULT '{}'")
        usage_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(usage_windows)").fetchall()
        }
        if "estimated_tokens" not in usage_columns:
            connection.execute("ALTER TABLE usage_windows ADD COLUMN estimated_tokens INTEGER NOT NULL DEFAULT 0")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_devices_user ON devices(user_id, revoked_at)")


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def upsert_device(
    *, device_id: str, device_name: str, platform: str, public_key_json_value: str
    , user_id: str | None = None
) -> None:
    now = iso_now()
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO devices (
                device_id, user_id, device_name, platform, public_key_json,
                first_seen_at, last_seen_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(device_id) DO UPDATE SET
                user_id = COALESCE(excluded.user_id, devices.user_id),
                device_name = excluded.device_name,
                platform = excluded.platform,
                last_seen_at = excluded.last_seen_at
            """,
            (device_id, user_id, device_name, platform, public_key_json_value, now, now),
        )


def get_device(device_id: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM devices WHERE device_id = ?", (device_id,)
        ).fetchone()
    return _row_to_dict(row)


def create_pairing(
    *,
    request_id: str,
    user_id: str | None = None,
    device_id: str,
    device_name: str,
    platform: str,
    public_key_json_value: str,
    client_nonce: str,
    ip_address: str | None,
    challenge: str,
    trusted_device: bool,
    expires_at: str,
) -> None:
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO pairing_requests (
                request_id, user_id, device_id, device_name, platform, public_key_json,
                client_nonce, ip_address, challenge, status, trusted_device, created_at, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'awaiting_signature', ?, ?, ?)
            """,
            (
                request_id,
                user_id,
                device_id,
                device_name,
                platform,
                public_key_json_value,
                client_nonce,
                ip_address,
                challenge,
                int(trusted_device),
                iso_now(),
                expires_at,
            ),
        )


def get_pairing(request_id: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM pairing_requests WHERE request_id = ?", (request_id,)
        ).fetchone()
    return _row_to_dict(row)


def get_active_pairing(device_id: str) -> dict[str, Any] | None:
    """Return the newest live pairing so a reconnect can reattach to it."""
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT * FROM pairing_requests
            WHERE device_id = ?
              AND status IN ('awaiting_signature', 'pending_approval')
              AND expires_at > ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (device_id, iso_now()),
        ).fetchone()
    return _row_to_dict(row)


def set_pairing_status(request_id: str, status: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE pairing_requests SET status = ? WHERE request_id = ?",
            (status, request_id),
        )


def mark_event(*, device_id: str | None, event: str, ip_address: str | None) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO connection_events (device_id, event, ip_address, created_at) VALUES (?, ?, ?, ?)",
            (device_id, event, ip_address, iso_now()),
        )


def list_pending_pairings() -> list[dict[str, Any]]:
    now = iso_now()
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM pairing_requests WHERE status = 'pending_approval' AND expires_at > ? ORDER BY created_at",
            (now,),
        ).fetchall()
    return [dict(row) for row in rows]


def count_active_pairings(*, device_id: str | None = None, ip_address: str | None = None) -> int:
    clauses = ["status IN ('awaiting_signature', 'pending_approval')", "expires_at > ?"]
    values: list[Any] = [iso_now()]
    if device_id is not None:
        clauses.append("device_id = ?")
        values.append(device_id)
    if ip_address is not None:
        clauses.append("ip_address = ?")
        values.append(ip_address)
    with _connect() as connection:
        row = connection.execute(
            f"SELECT COUNT(*) AS count FROM pairing_requests WHERE {' AND '.join(clauses)}",
            values,
        ).fetchone()
    return int(row["count"])


def expire_old_pairings() -> None:
    old_events = datetime.fromtimestamp(
        utc_now().timestamp() - 7 * 24 * 60 * 60, timezone.utc
    ).isoformat()
    with _connect() as connection:
        connection.execute(
            "UPDATE pairing_requests SET status = 'expired' WHERE status IN ('awaiting_signature', 'pending_approval') AND expires_at <= ?",
            (iso_now(),),
        )
        connection.execute(
            "DELETE FROM connection_events WHERE created_at < ?",
            (old_events,),
        )


def approve_device(device_id: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE devices SET approved_at = COALESCE(approved_at, ?), revoked_at = NULL WHERE device_id = ?",
            (iso_now(), device_id),
        )


def authorize_pairing(request_id: str) -> str | None:
    """Atomically approve one pending request and issue exactly one session token."""
    token = secrets.token_urlsafe(48)
    now = utc_now()
    expires_at = datetime.fromtimestamp(
        now.timestamp() + config.SESSION_TTL_SECONDS, timezone.utc
    ).isoformat()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        pairing = connection.execute(
            "SELECT device_id, status, expires_at FROM pairing_requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if pairing is None or pairing["status"] != "pending_approval":
            connection.rollback()
            return None
        if datetime.fromisoformat(pairing["expires_at"]) <= now:
            connection.execute(
                "UPDATE pairing_requests SET status = 'expired' WHERE request_id = ? AND status = 'pending_approval'",
                (request_id,),
            )
            connection.commit()
            return None
        updated = connection.execute(
            "UPDATE pairing_requests SET status = 'authorized' WHERE request_id = ? AND status = 'pending_approval'",
            (request_id,),
        )
        if updated.rowcount != 1:
            connection.rollback()
            return None
        connection.execute(
            "UPDATE devices SET approved_at = COALESCE(approved_at, ?), revoked_at = NULL WHERE device_id = ?",
            (now.isoformat(), pairing["device_id"]),
        )
        connection.execute(
            "INSERT INTO sessions (token_hash, device_id, issued_at, expires_at) VALUES (?, ?, ?, ?)",
            (token_hash, pairing["device_id"], now.isoformat(), expires_at),
        )
        connection.commit()
    return token


def create_user(
    *,
    user_id: str,
    email: str,
    display_name: str,
    password_hash: str,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = iso_now()
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO users (user_id, email, display_name, password_hash, profile_json, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (user_id, email, display_name, password_hash, json.dumps(profile or {}, ensure_ascii=False), now, now),
        )
    return get_user(user_id) or {}


def get_user(user_id: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return _row_to_dict(row)


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    return _row_to_dict(row)


def get_or_create_identity_user(
    *,
    issuer: str,
    subject: str,
    email: str,
    display_name: str,
    password_hash: str,
    profile: dict[str, Any] | None = None,
    allow_local_fixture_link: bool = False,
) -> dict[str, Any]:
    """Resolve a federated account by issuer+subject; never merge by email."""
    now = iso_now()
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        linked = connection.execute(
            """
            SELECT users.* FROM identity_links
            JOIN users ON users.user_id = identity_links.user_id
            WHERE identity_links.issuer = ? AND identity_links.subject = ?
            """,
            (issuer, subject),
        ).fetchone()
        if linked is not None:
            if linked["status"] != "active":
                connection.rollback()
                return {"status": "inactive"}
            connection.execute(
                "UPDATE users SET last_login_at = ?, updated_at = ? WHERE user_id = ?",
                (now, now, linked["user_id"]),
            )
            connection.commit()
            return {"status": "existing", "user": dict(linked)}

        # E-mail is descriptive profile data. It is not sufficient evidence to
        # merge an existing native AIvyn account with this external identity.
        conflict = connection.execute(
            "SELECT user_id, profile_json, status FROM users WHERE email = ?", (email,)
        ).fetchone()
        if conflict is not None:
            try:
                existing_profile = json.loads(conflict["profile_json"] or "{}")
            except (TypeError, json.JSONDecodeError):
                existing_profile = {}
            if allow_local_fixture_link and existing_profile.get("local_test_only") is True:
                try:
                    connection.execute(
                        "INSERT INTO identity_links (issuer, subject, user_id, linked_at, email_at_link) VALUES (?, ?, ?, ?, ?)",
                        (issuer, subject, conflict["user_id"], now, email),
                    )
                except sqlite3.IntegrityError:
                    connection.rollback()
                    return {"status": "email_conflict"}
                connection.execute(
                    "UPDATE users SET last_login_at = ?, updated_at = ? WHERE user_id = ?",
                    (now, now, conflict["user_id"]),
                )
                connection.commit()
                linked_user = connection.execute(
                    "SELECT * FROM users WHERE user_id = ?", (conflict["user_id"],)
                ).fetchone()
                return {"status": "linked_fixture", "user": dict(linked_user)}
            connection.rollback()
            return {"status": "email_conflict"}

        user_id = f"usr_{secrets.token_urlsafe(18)}"
        connection.execute(
            """
            INSERT INTO users (
                user_id, email, display_name, password_hash, profile_json,
                status, created_at, updated_at, last_login_at
            ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?)
            """,
            (
                user_id,
                email,
                display_name[:80] or email.split("@", 1)[0],
                password_hash,
                json.dumps(profile or {}, ensure_ascii=False),
                now,
                now,
                now,
            ),
        )
        connection.execute(
            """
            INSERT INTO identity_links (issuer, subject, user_id, linked_at, email_at_link)
            VALUES (?, ?, ?, ?, ?)
            """,
            (issuer, subject, user_id, now, email),
        )
        connection.commit()
        user = connection.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return {"status": "created", "user": _row_to_dict(user)}


def issue_oidc_login_ticket(*, user_id: str, ttl_seconds: int = 90) -> str:
    ticket = secrets.token_urlsafe(48)
    now = utc_now()
    expires_at = datetime.fromtimestamp(now.timestamp() + ttl_seconds, timezone.utc).isoformat()
    ticket_hash = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
    with _connect() as connection:
        connection.execute("DELETE FROM oidc_login_tickets WHERE expires_at <= ? OR consumed_at IS NOT NULL", (now.isoformat(),))
        connection.execute(
            "INSERT INTO oidc_login_tickets (ticket_hash, user_id, issued_at, expires_at) VALUES (?, ?, ?, ?)",
            (ticket_hash, user_id, now.isoformat(), expires_at),
        )
    return ticket


def consume_oidc_login_ticket(*, ticket: str, user_agent: str | None = None) -> dict[str, Any] | None:
    if not ticket or len(ticket) > 256:
        return None
    now = utc_now()
    ticket_hash = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
    session_token = secrets.token_urlsafe(48)
    session_hash = hashlib.sha256(session_token.encode("utf-8")).hexdigest()
    expires_at = datetime.fromtimestamp(
        now.timestamp() + config.ACCOUNT_SESSION_TTL_SECONDS, timezone.utc
    ).isoformat()
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """
            SELECT oidc_login_tickets.*, users.email, users.display_name, users.profile_json,
                   users.status, users.created_at
            FROM oidc_login_tickets
            JOIN users ON users.user_id = oidc_login_tickets.user_id
            WHERE oidc_login_tickets.ticket_hash = ?
            """,
            (ticket_hash,),
        ).fetchone()
        if (
            row is None
            or row["consumed_at"] is not None
            or datetime.fromisoformat(row["expires_at"]) <= now
            or row["status"] != "active"
        ):
            connection.rollback()
            return None
        connection.execute(
            "UPDATE oidc_login_tickets SET consumed_at = ? WHERE ticket_hash = ? AND consumed_at IS NULL",
            (now.isoformat(), ticket_hash),
        )
        connection.execute(
            """
            INSERT INTO account_sessions (token_hash, user_id, issued_at, expires_at, user_agent)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_hash, row["user_id"], now.isoformat(), expires_at, user_agent),
        )
        connection.execute(
            "UPDATE users SET last_login_at = ?, updated_at = ? WHERE user_id = ?",
            (now.isoformat(), now.isoformat(), row["user_id"]),
        )
        connection.commit()
        user = connection.execute("SELECT * FROM users WHERE user_id = ?", (row["user_id"],)).fetchone()
    return {"user": _row_to_dict(user), "session_token": session_token}


def touch_user_login(user_id: str) -> None:
    now = iso_now()
    with _connect() as connection:
        connection.execute(
            "UPDATE users SET last_login_at = ?, updated_at = ? WHERE user_id = ?",
            (now, now, user_id),
        )


def mark_audit_event(*, user_id: str | None, event: str, metadata: dict[str, Any] | None = None) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO audit_events (user_id, event, created_at, metadata_json) VALUES (?, ?, ?, ?)",
            (user_id, event, iso_now(), json.dumps(metadata or {}, ensure_ascii=False)),
        )


def issue_account_session(*, user_id: str, user_agent: str | None = None) -> str:
    token = secrets.token_urlsafe(48)
    now = utc_now()
    expires_at = datetime.fromtimestamp(
        now.timestamp() + config.ACCOUNT_SESSION_TTL_SECONDS, timezone.utc
    ).isoformat()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO account_sessions (token_hash, user_id, issued_at, expires_at, user_agent)
            VALUES (?, ?, ?, ?, ?)
            """,
            (token_hash, user_id, now.isoformat(), expires_at, user_agent),
        )
    return token


def issue_desktop_auth_code(
    *, user_id: str, account_session_hash: str, return_uri: str, state: str
) -> tuple[str, str] | None:
    """Issue a short-lived browser-to-desktop code bound to one web session."""
    code = secrets.token_urlsafe(48)
    now = utc_now()
    expires_at = datetime.fromtimestamp(
        now.timestamp() + config.DESKTOP_AUTH_CODE_TTL_SECONDS, timezone.utc
    ).isoformat()
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    state_hash = hashlib.sha256(state.encode("utf-8")).hexdigest()
    with _connect() as connection:
        # Serialize the limit check with the insert so concurrent browser
        # requests cannot both observe the same pending-count snapshot.
        connection.execute("BEGIN IMMEDIATE")
        pending = connection.execute(
            """
            SELECT COUNT(*) AS count FROM desktop_auth_codes
            WHERE account_session_hash = ? AND consumed_at IS NULL AND expires_at > ?
            """,
            (account_session_hash, now.isoformat()),
        ).fetchone()
        if pending is not None and pending["count"] >= config.DESKTOP_AUTH_MAX_PENDING_CODES:
            return None
        connection.execute(
            """
            INSERT INTO desktop_auth_codes (
                code_hash, user_id, account_session_hash, return_uri, state_hash,
                issued_at, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code_hash,
                user_id,
                account_session_hash,
                return_uri,
                state_hash,
                now.isoformat(),
                expires_at,
            ),
        )
    return code, expires_at


def exchange_desktop_auth_code(
    *, code: str, return_uri: str, state: str, user_agent: str | None = None
) -> dict[str, Any] | None:
    """Consume one desktop code and mint a fresh account session atomically."""
    if not code or len(code) > 256:
        return None
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    state_hash = hashlib.sha256(state.encode("utf-8")).hexdigest()
    now = utc_now()
    session_token = secrets.token_urlsafe(48)
    session_hash = hashlib.sha256(session_token.encode("utf-8")).hexdigest()
    session_expires_at = datetime.fromtimestamp(
        now.timestamp() + config.ACCOUNT_SESSION_TTL_SECONDS, timezone.utc
    ).isoformat()

    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """
            SELECT desktop_auth_codes.*, account_sessions.revoked_at AS source_revoked_at,
                   account_sessions.expires_at AS source_expires_at,
                   users.email, users.display_name, users.profile_json, users.status,
                   users.created_at
            FROM desktop_auth_codes
            JOIN account_sessions
              ON account_sessions.token_hash = desktop_auth_codes.account_session_hash
             AND account_sessions.user_id = desktop_auth_codes.user_id
            JOIN users ON users.user_id = desktop_auth_codes.user_id
            WHERE desktop_auth_codes.code_hash = ?
            """,
            (code_hash,),
        ).fetchone()
        if (
            row is None
            or row["consumed_at"] is not None
            or row["return_uri"] != return_uri
            or row["state_hash"] != state_hash
            or datetime.fromisoformat(row["expires_at"]) <= now
            or row["source_revoked_at"] is not None
            or datetime.fromisoformat(row["source_expires_at"]) <= now
            or row["status"] != "active"
        ):
            connection.rollback()
            return None

        consumed = connection.execute(
            """
            UPDATE desktop_auth_codes SET consumed_at = ?
            WHERE code_hash = ? AND consumed_at IS NULL
            """,
            (now.isoformat(), code_hash),
        )
        if consumed.rowcount != 1:
            connection.rollback()
            return None
        connection.execute(
            """
            INSERT INTO account_sessions (token_hash, user_id, issued_at, expires_at, user_agent)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_hash, row["user_id"], now.isoformat(), session_expires_at, user_agent),
        )
        connection.commit()

    return {
        "session_token": session_token,
        "expires_at": session_expires_at,
        "user": {
            "user_id": row["user_id"],
            "email": row["email"],
            "display_name": row["display_name"],
            "profile_json": row["profile_json"],
            "created_at": row["created_at"],
        },
    }


def validate_account_session(token: str) -> dict[str, Any] | None:
    if not token or len(token) > 256:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT account_sessions.*, users.email, users.display_name, users.status
            FROM account_sessions JOIN users ON users.user_id = account_sessions.user_id
            WHERE account_sessions.token_hash = ?
              AND account_sessions.revoked_at IS NULL
              AND users.status = 'active'
            """,
            (token_hash,),
        ).fetchone()
    if row is None:
        return None
    result = dict(row)
    if datetime.fromisoformat(result["expires_at"]) <= utc_now():
        return None
    return result


def revoke_account_session(token: str) -> bool:
    if not token:
        return False
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        updated = connection.execute(
            "UPDATE account_sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL",
            (iso_now(), token_hash),
        )
    return updated.rowcount == 1


def set_device_owner(*, device_id: str, user_id: str) -> bool:
    with _connect() as connection:
        updated = connection.execute(
            "UPDATE devices SET user_id = ? WHERE device_id = ? AND (user_id IS NULL OR user_id = ?)",
            (user_id, device_id, user_id),
        )
    return updated.rowcount == 1


def list_user_devices(user_id: str) -> list[dict[str, Any]]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT device_id, user_id, device_name, platform, first_seen_at, last_seen_at, approved_at, revoked_at FROM devices WHERE user_id = ? ORDER BY last_seen_at DESC",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def deny_pairing(request_id: str) -> bool:
    with _connect() as connection:
        updated = connection.execute(
            "UPDATE pairing_requests SET status = 'denied' WHERE request_id = ? AND status = 'pending_approval'",
            (request_id,),
        )
    return updated.rowcount == 1


def revoke_device(device_id: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE devices SET revoked_at = ? WHERE device_id = ?", (iso_now(), device_id)
        )
        connection.execute(
            "UPDATE sessions SET revoked_at = ? WHERE device_id = ? AND revoked_at IS NULL",
            (iso_now(), device_id),
        )


def revoke_all_connections() -> int:
    """Revoke every live session and require fresh approval on next pairing."""
    now = iso_now()
    with _connect() as connection:
        session_result = connection.execute(
            "UPDATE sessions SET revoked_at = ? WHERE revoked_at IS NULL", (now,)
        )
        connection.execute(
            "UPDATE devices SET approved_at = NULL, revoked_at = NULL WHERE approved_at IS NOT NULL OR revoked_at IS NOT NULL"
        )
        connection.execute(
            "UPDATE pairing_requests SET status = 'revoked' WHERE status IN ('awaiting_signature', 'pending_approval')"
        )
    return session_result.rowcount


def issue_session(device_id: str) -> str:
    token = secrets.token_urlsafe(48)
    now = utc_now()
    expires = now.timestamp() + config.SESSION_TTL_SECONDS
    expires_at = datetime.fromtimestamp(expires, timezone.utc).isoformat()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        connection.execute(
            "INSERT INTO sessions (token_hash, device_id, issued_at, expires_at) VALUES (?, ?, ?, ?)",
            (token_hash, device_id, now.isoformat(), expires_at),
        )
    return token


def validate_session(token: str) -> dict[str, Any] | None:
    if not token or len(token) > 256:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT sessions.*, devices.device_name, devices.platform, devices.user_id
            FROM sessions JOIN devices ON devices.device_id = sessions.device_id
            WHERE sessions.token_hash = ?
              AND sessions.revoked_at IS NULL
              AND devices.approved_at IS NOT NULL
              AND devices.revoked_at IS NULL
            """,
            (token_hash,),
        ).fetchone()
    if row is None:
        return None
    result = dict(row)
    if datetime.fromisoformat(result["expires_at"]) <= utc_now():
        return None
    return result


def refresh_session(token: str) -> dict[str, Any] | None:
    """Validate an active session without extending its original lifetime."""
    if not token or len(token) > 256:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = utc_now()
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT sessions.*, devices.device_name, devices.platform, devices.user_id
            FROM sessions JOIN devices ON devices.device_id = sessions.device_id
            WHERE sessions.token_hash = ?
              AND sessions.revoked_at IS NULL
              AND devices.approved_at IS NOT NULL
              AND devices.revoked_at IS NULL
            """,
            (token_hash,),
        ).fetchone()
        if row is None or datetime.fromisoformat(row["expires_at"]) <= now:
            return None
    result = dict(row)
    return result

