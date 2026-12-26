from __future__ import annotations

import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from . import config, db


WINDOWS = {
    "five_hour": (timedelta(hours=5), "Limite de 5 horas"),
    "weekly": (timedelta(days=7), "Limite semanal"),
}
RESERVATION_TTL = timedelta(minutes=10)


@dataclass(frozen=True)
class UsageWindow:
    window_id: int
    starts_at: datetime
    ends_at: datetime
    used_tokens: int
    reserved_tokens: int


class QuotaExceeded(Exception):
    def __init__(self, window_kind: str, window: UsageWindow, limit_tokens: int) -> None:
        self.window_kind = window_kind
        self.window = window
        self.limit_tokens = limit_tokens
        self.remaining_tokens = max(0, limit_tokens - window.used_tokens - window.reserved_tokens)
        self.message = WINDOWS[window_kind][1]
        super().__init__(self.message)

    def as_detail(self) -> dict[str, Any]:
        return {
            "code": "usage_limit_reached",
            "message": f"{self.message} atingido. O uso será liberado novamente no horário informado.",
            "window": self.window_kind,
            "used_tokens": self.window.used_tokens + self.window.reserved_tokens,
            "limit_tokens": self.limit_tokens,
            "remaining_tokens": self.remaining_tokens,
            "reset_at": self.window.ends_at.isoformat(),
            "plan": "free",
        }


def _utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return _utc(parsed)


def _limit(window_kind: str) -> int:
    value = config.FREE_PLAN_FIVE_HOUR_TOKEN_LIMIT if window_kind == "five_hour" else config.FREE_PLAN_WEEKLY_TOKEN_LIMIT
    if value < 1:
        raise RuntimeError(f"Free plan token limit must be positive for {window_kind}")
    return value


def _window(row: sqlite3.Row) -> UsageWindow:
    return UsageWindow(
        window_id=int(row["window_id"]),
        starts_at=_parse(row["starts_at"]),
        ends_at=_parse(row["ends_at"]),
        used_tokens=int(row["used_tokens"]),
        reserved_tokens=int(row["reserved_tokens"]),
    )


def _current_window(
    connection: sqlite3.Connection,
    user_id: str,
    window_kind: str,
    now: datetime,
) -> UsageWindow:
    row = connection.execute(
        "SELECT * FROM usage_windows WHERE user_id = ? AND window_kind = ? AND is_current = 1",
        (user_id, window_kind),
    ).fetchone()
    if row and _parse(row["ends_at"]) > now:
        return _window(row)

    if row:
        connection.execute(
            "UPDATE usage_windows SET is_current = 0 WHERE window_id = ?",
            (row["window_id"],),
        )
    duration = WINDOWS[window_kind][0]
    ends_at = now + duration
    cursor = connection.execute(
        """
        INSERT INTO usage_windows (user_id, window_kind, starts_at, ends_at, is_current)
        VALUES (?, ?, ?, ?, 1)
        """,
        (user_id, window_kind, now.isoformat(), ends_at.isoformat()),
    )
    return UsageWindow(cursor.lastrowid, now, ends_at, 0, 0)


def _expire_reservations(connection: sqlite3.Connection, user_id: str, now: datetime) -> None:
    expired = connection.execute(
        """
        SELECT reservation_id, five_hour_window_id, weekly_window_id, reserved_tokens
        FROM usage_reservations
        WHERE user_id = ? AND status = 'reserved' AND expires_at <= ?
        """,
        (user_id, now.isoformat()),
    ).fetchall()
    for row in expired:
        for column in ("five_hour_window_id", "weekly_window_id"):
            connection.execute(
                "UPDATE usage_windows SET reserved_tokens = MAX(0, reserved_tokens - ?) WHERE window_id = ?",
                (row["reserved_tokens"], row[column]),
            )
        connection.execute(
            "UPDATE usage_reservations SET status = 'expired' WHERE reservation_id = ?",
            (row["reservation_id"],),
        )


def reserve(user_id: str, requested_tokens: int, *, now: datetime | None = None) -> str:
    if requested_tokens < 1:
        raise ValueError("A usage reservation must contain at least one token")
    timestamp = _utc(now or db.utc_now())
    reservation_id = secrets.token_urlsafe(24)
    connection = db._connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        _expire_reservations(connection, user_id, timestamp)
        windows = {
            kind: _current_window(connection, user_id, kind, timestamp)
            for kind in WINDOWS
        }
        for kind, window in windows.items():
            if window.used_tokens + window.reserved_tokens + requested_tokens > _limit(kind):
                raise QuotaExceeded(kind, window, _limit(kind))
        connection.execute(
            "UPDATE usage_windows SET reserved_tokens = reserved_tokens + ? WHERE window_id IN (?, ?)",
            (requested_tokens, windows["five_hour"].window_id, windows["weekly"].window_id),
        )
        connection.execute(
            """
            INSERT INTO usage_reservations (
                reservation_id, user_id, five_hour_window_id, weekly_window_id,
                reserved_tokens, created_at, expires_at, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'reserved')
            """,
            (
                reservation_id,
                user_id,
                windows["five_hour"].window_id,
                windows["weekly"].window_id,
                requested_tokens,
                timestamp.isoformat(),
                (timestamp + RESERVATION_TTL).isoformat(),
            ),
        )
        connection.commit()
        return reservation_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def settle(reservation_id: str, actual_tokens: int, *, estimated: bool = False) -> bool:
    actual = max(0, int(actual_tokens))
    connection = db._connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM usage_reservations WHERE reservation_id = ?",
            (reservation_id,),
        ).fetchone()
        if not row or row["status"] not in {"reserved", "expired"}:
            connection.rollback()
            return False
        if row["status"] == "reserved":
            for column in ("five_hour_window_id", "weekly_window_id"):
                connection.execute(
                    "UPDATE usage_windows SET reserved_tokens = MAX(0, reserved_tokens - ?) WHERE window_id = ?",
                    (row["reserved_tokens"], row[column]),
                )
        for column in ("five_hour_window_id", "weekly_window_id"):
            connection.execute(
                "UPDATE usage_windows SET used_tokens = used_tokens + ?, estimated_tokens = estimated_tokens + ? WHERE window_id = ?",
                (actual, actual if estimated else 0, row[column]),
            )
        connection.execute(
            "UPDATE usage_reservations SET status = 'settled' WHERE reservation_id = ?",
            (reservation_id,),
        )
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def release(reservation_id: str) -> bool:
    connection = db._connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM usage_reservations WHERE reservation_id = ?",
            (reservation_id,),
        ).fetchone()
        if not row or row["status"] != "reserved":
            connection.rollback()
            return False
        for column in ("five_hour_window_id", "weekly_window_id"):
            connection.execute(
                "UPDATE usage_windows SET reserved_tokens = MAX(0, reserved_tokens - ?) WHERE window_id = ?",
                (row["reserved_tokens"], row[column]),
            )
        connection.execute(
            "UPDATE usage_reservations SET status = 'released' WHERE reservation_id = ?",
            (reservation_id,),
        )
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def snapshot(user_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    timestamp = _utc(now or db.utc_now())
    result: dict[str, Any] = {
        "plan": {"id": "free", "name": "Grátis"},
        "windows": {},
    }
    with db._connect() as connection:
        for kind in WINDOWS:
            row = connection.execute(
                "SELECT * FROM usage_windows WHERE user_id = ? AND window_kind = ? AND is_current = 1",
                (user_id, kind),
            ).fetchone()
            limit = _limit(kind)
            if not row or _parse(row["ends_at"]) <= timestamp:
                used = 0
                reserved = 0
                reset_at = None
            else:
                used = int(row["used_tokens"])
                reserved = int(row["reserved_tokens"])
                reset_at = row["ends_at"]
            result["windows"][kind] = {
                "used_tokens": used + reserved,
                "committed_tokens": used,
                "pending_tokens": reserved,
                "limit_tokens": limit,
                "remaining_tokens": max(0, limit - used - reserved),
                "reset_at": reset_at,
            }
            result["estimated"] = bool(row and _parse(row["ends_at"]) > timestamp and int(row["estimated_tokens"]) > 0)
    return result

