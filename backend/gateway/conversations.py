from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from . import config


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    config.ensure_directories()
    connection = sqlite3.connect(config.DB_PATH, timeout=10, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_conversations_owner_updated
                ON conversations(user_id, updated_at DESC);
            CREATE TABLE IF NOT EXISTS conversation_messages (
                message_id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                attachments_json TEXT NOT NULL DEFAULT '[]',
                local_context_approved INTEGER NOT NULL DEFAULT 0,
                state TEXT NOT NULL DEFAULT 'complete',
                response_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conversation_id) REFERENCES conversations(conversation_id) ON DELETE CASCADE,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_conversation_request_id
                ON conversation_messages(user_id, message_id) WHERE role = 'user';
            CREATE INDEX IF NOT EXISTS idx_conversation_messages_owner
                ON conversation_messages(user_id, conversation_id, created_at);
            """
        )
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(conversation_messages)")}
        if "attachments_json" not in columns:
            connection.execute(
                "ALTER TABLE conversation_messages ADD COLUMN attachments_json TEXT NOT NULL DEFAULT '[]'"
            )
        if "local_context_approved" not in columns:
            connection.execute(
                "ALTER TABLE conversation_messages ADD COLUMN local_context_approved INTEGER NOT NULL DEFAULT 0"
            )


class TurnAlreadyExists(Exception):
    def __init__(self, response: dict[str, Any] | None) -> None:
        super().__init__("conversation turn already exists")
        self.response = response


class ConversationNotFound(Exception):
    pass


def begin_turn(
    *,
    user_id: str,
    conversation_id: str | None,
    message_id: str,
    content: str,
    attachments: list[dict[str, Any]] | None = None,
    local_context_approved: bool = False,
) -> tuple[str, list[dict[str, str]]]:
    """Atomically reserve a user turn and return server-owned model history."""
    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        previous = connection.execute(
            "SELECT state, response_json FROM conversation_messages "
            "WHERE user_id = ? AND message_id = ? AND role = 'user'",
            (user_id, message_id),
        ).fetchone()
        if previous is not None:
            response = json.loads(previous["response_json"]) if previous["response_json"] else None
            connection.rollback()
            raise TurnAlreadyExists(response)

        now = _now()
        if conversation_id is None:
            conversation_id = str(uuid.uuid4())
            title = " ".join(content.split())[:80] or "Nova conversa"
            connection.execute(
                "INSERT INTO conversations(conversation_id, user_id, title, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (conversation_id, user_id, title, now, now),
            )
        else:
            owned = connection.execute(
                "SELECT 1 FROM conversations WHERE conversation_id = ? AND user_id = ?",
                (conversation_id, user_id),
            ).fetchone()
            if owned is None:
                connection.rollback()
                raise ConversationNotFound
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE conversation_id = ? AND user_id = ?",
                (now, conversation_id, user_id),
            )

        safe_attachments = attachments or []
        connection.execute(
            "INSERT INTO conversation_messages(message_id, conversation_id, user_id, role, content, attachments_json, local_context_approved, state, created_at) "
            "VALUES (?, ?, ?, 'user', ?, ?, ?, 'pending', ?)",
            (message_id, conversation_id, user_id, content, json.dumps(safe_attachments, ensure_ascii=False), int(local_context_approved), now),
        )
        rows = connection.execute(
            "SELECT role, content FROM conversation_messages "
            "WHERE user_id = ? AND conversation_id = ? AND (state = 'complete' OR message_id = ?) "
            "ORDER BY created_at DESC, rowid DESC LIMIT 20",
            (user_id, conversation_id, message_id),
        ).fetchall()
        messages = []
        for row in reversed(rows):
            # File bytes and extracted text stay on the user's computer.
            # Only an excerpt the user explicitly pasted into `content` is model context.
            messages.append({"role": row["role"], "content": row["content"]})
        connection.commit()
        return conversation_id, messages
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.close()


def complete_turn(
    *,
    user_id: str,
    conversation_id: str,
    message_id: str,
    assistant_content: str,
    response: dict[str, Any],
    message_state: str = "complete",
) -> bool:
    """Save the result only if the owned conversation still exists."""
    assistant_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"aivyn:{user_id}:{message_id}:assistant"))
    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        turn = connection.execute(
            "SELECT 1 FROM conversation_messages m JOIN conversations c "
            "ON c.conversation_id = m.conversation_id AND c.user_id = m.user_id "
            "WHERE m.user_id = ? AND m.conversation_id = ? AND m.message_id = ? "
            "AND m.role = 'user' AND m.state = 'pending'",
            (user_id, conversation_id, message_id),
        ).fetchone()
        if turn is None:
            connection.rollback()
            return False
        now = _now()
        connection.execute(
            "INSERT INTO conversation_messages(message_id, conversation_id, user_id, role, content, state, created_at) "
            "VALUES (?, ?, ?, 'assistant', ?, ?, ?)",
            (assistant_id, conversation_id, user_id, assistant_content, message_state, now),
        )
        connection.execute(
            "UPDATE conversation_messages SET state = ?, response_json = ? "
            "WHERE user_id = ? AND message_id = ? AND role = 'user'",
            (message_state, json.dumps(response, ensure_ascii=False), user_id, message_id),
        )
        connection.execute(
            "UPDATE conversations SET updated_at = ? WHERE conversation_id = ? AND user_id = ?",
            (now, conversation_id, user_id),
        )
        connection.commit()
        return True
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.close()


def fail_turn(*, user_id: str, message_id: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE conversation_messages SET state = 'failed' "
            "WHERE user_id = ? AND message_id = ? AND role = 'user' AND state = 'pending'",
            (user_id, message_id),
        )


def list_conversations(
    *,
    user_id: str,
    limit: int = 50,
    before_updated_at: str | None = None,
    before_conversation_id: str | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    cursor_filter = ""
    parameters: tuple[Any, ...]
    if before_updated_at is not None and before_conversation_id is not None:
        cursor_filter = "AND (c.updated_at < ? OR (c.updated_at = ? AND c.conversation_id < ?))"
        parameters = (user_id, before_updated_at, before_updated_at, before_conversation_id)
    else:
        parameters = (user_id,)
    page_limit = max(1, min(limit, 100))
    with _connect() as connection:
        rows = connection.execute(
            "SELECT c.conversation_id, c.title, c.created_at, c.updated_at, "
            "(SELECT COUNT(*) FROM conversation_messages m WHERE m.conversation_id = c.conversation_id "
            "AND m.user_id = c.user_id) AS message_count "
            f"FROM conversations c WHERE c.user_id = ? {cursor_filter} "
            "ORDER BY c.updated_at DESC, c.conversation_id DESC LIMIT ?",
            (*parameters, page_limit + 1),
        ).fetchall()
    return [dict(row) for row in rows[:page_limit]], len(rows) > page_limit


def get_conversation(
    *, user_id: str, conversation_id: str, limit: int = 100, before_message_id: str | None = None
) -> dict[str, Any] | None:
    with _connect() as connection:
        conversation = connection.execute(
            "SELECT conversation_id, title, created_at, updated_at FROM conversations "
            "WHERE user_id = ? AND conversation_id = ?",
            (user_id, conversation_id),
        ).fetchone()
        if conversation is None:
            return None
        total = connection.execute(
            "SELECT COUNT(*) AS count FROM conversation_messages WHERE user_id = ? AND conversation_id = ?",
            (user_id, conversation_id),
        ).fetchone()["count"]
        before_rowid = None
        if before_message_id:
            cursor = connection.execute(
                "SELECT rowid FROM conversation_messages WHERE user_id = ? AND conversation_id = ? AND message_id = ?",
                (user_id, conversation_id, before_message_id),
            ).fetchone()
            if cursor is None:
                return None
            before_rowid = int(cursor["rowid"])
        cursor_filter = "AND rowid < ?" if before_rowid is not None else ""
        parameters: tuple[Any, ...] = (user_id, conversation_id, before_rowid, limit + 1) if before_rowid is not None else (user_id, conversation_id, limit + 1)
        rows = connection.execute(
            "SELECT message_id, role, content, attachments_json, local_context_approved, state, created_at FROM conversation_messages "
            f"WHERE user_id = ? AND conversation_id = ? {cursor_filter} ORDER BY rowid DESC LIMIT ?",
            parameters,
        ).fetchall()
    result = dict(conversation)
    page_limit = max(1, min(limit, 500))
    result["message_count"] = int(total)
    result["has_more"] = len(rows) > page_limit
    messages = []
    for row in reversed(rows[:page_limit]):
        message = dict(row)
        try:
            attachments = json.loads(message.pop("attachments_json") or "[]")
        except json.JSONDecodeError:
            attachments = []
            message.pop("attachments_json", None)
        if not isinstance(attachments, list):
            attachments = []
        message["attachments"] = [
            {
                "name": item.get("name", "arquivo"),
                "media_type": item.get("media_type", "application/octet-stream"),
                "size_bytes": item.get("size_bytes", 0),
            }
            for item in attachments
            if isinstance(item, dict)
        ]
        message["local_context_approved"] = bool(message.get("local_context_approved", 0))
        messages.append(message)
    result["messages"] = messages
    return result


def get_message(*, user_id: str, conversation_id: str, message_id: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT message_id, role, content FROM conversation_messages "
            "WHERE user_id = ? AND conversation_id = ? AND message_id = ? AND role = 'user'",
            (user_id, conversation_id, message_id),
        ).fetchone()
    return dict(row) if row else None


def find_message(*, user_id: str, message_id: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT conversation_id, message_id, state FROM conversation_messages "
            "WHERE user_id = ? AND message_id = ? AND role = 'user'",
            (user_id, message_id),
        ).fetchone()
    return dict(row) if row else None


def delete_conversation(*, user_id: str, conversation_id: str) -> bool:
    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            "DELETE FROM conversations WHERE user_id = ? AND conversation_id = ?",
            (user_id, conversation_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.close()


def create_branch(*, user_id: str, conversation_id: str) -> dict[str, str] | None:
    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        source = connection.execute(
            "SELECT title FROM conversations WHERE user_id = ? AND conversation_id = ?",
            (user_id, conversation_id),
        ).fetchone()
        if source is None:
            connection.rollback()
            return None
        now = _now()
        branch_id = str(uuid.uuid4())
        title = f"{source['title']} (ramificação)"[:128]
        connection.execute(
            "INSERT INTO conversations(conversation_id, user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (branch_id, user_id, title, now, now),
        )
        rows = connection.execute(
            "SELECT role, content, attachments_json, created_at FROM conversation_messages "
            "WHERE user_id = ? AND conversation_id = ? AND state = 'complete' ORDER BY rowid ASC",
            (user_id, conversation_id),
        ).fetchall()
        for row in rows:
            connection.execute(
                "INSERT INTO conversation_messages(message_id, conversation_id, user_id, role, content, attachments_json, state, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, 'complete', ?)",
                (
                    str(uuid.uuid4()),
                    branch_id,
                    user_id,
                    row["role"],
                    row["content"],
                    row["attachments_json"] or "[]",
                    row["created_at"],
                ),
            )
        connection.commit()
        return {"conversation_id": branch_id, "title": title}
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.close()
