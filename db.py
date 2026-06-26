"""Слой доступа к данным (SQLite).

Хранит заявки, собранные через FSM-диалог. Используется стандартный
модуль sqlite3 без внешних ORM — чтобы шаблон оставался лёгким.

Запись выполняется в отдельном потоке через asyncio.to_thread,
поэтому блокирующий sqlite3 не тормозит event loop.
"""

from __future__ import annotations

import asyncio
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Application:
    """Заявка, оставленная пользователем."""

    id: int
    user_id: int
    name: str
    email: str
    message: str
    created_at: str


_SCHEMA = """
CREATE TABLE IF NOT EXISTS applications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL,
    message    TEXT    NOT NULL,
    created_at TEXT    NOT NULL
);
"""


class Database:
    """Тонкая обёртка над sqlite3 с асинхронным API.

    Соединение открывается один раз и переиспользуется. Все обращения
    к БД выполняются в пуле потоков, чтобы не блокировать event loop.
    """

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)
        self._conn: sqlite3.Connection | None = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        """Открывает соединение и создаёт схему при необходимости."""
        self._conn = await asyncio.to_thread(
            sqlite3.connect,
            self._path,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        await asyncio.to_thread(self._conn.executescript, _SCHEMA)
        await asyncio.to_thread(self._conn.commit)

    async def close(self) -> None:
        """Закрывает соединение, если оно было открыто."""
        if self._conn is not None:
            await asyncio.to_thread(self._conn.close)
            self._conn = None

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("База данных не инициализирована: вызовите connect().")
        return self._conn

    async def save_application(
        self,
        *,
        user_id: int,
        name: str,
        email: str,
        message: str,
    ) -> int:
        """Сохраняет заявку и возвращает её ID."""
        conn = self._require_conn()
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

        def _insert() -> int:
            cur = conn.execute(
                "INSERT INTO applications "
                "(user_id, name, email, message, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, name, email, message, created_at),
            )
            conn.commit()
            return int(cur.lastrowid)

        async with self._lock:
            return await asyncio.to_thread(_insert)

    async def list_applications(self, limit: int = 20) -> list[Application]:
        """Возвращает последние заявки (по убыванию даты)."""
        conn = self._require_conn()

        def _select() -> list[Application]:
            rows = conn.execute(
                "SELECT id, user_id, name, email, message, created_at "
                "FROM applications ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                Application(
                    id=row["id"],
                    user_id=row["user_id"],
                    name=row["name"],
                    email=row["email"],
                    message=row["message"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

        async with self._lock:
            return await asyncio.to_thread(_select)

    async def count_applications(self) -> int:
        """Возвращает общее число заявок."""
        conn = self._require_conn()

        def _count() -> int:
            row = conn.execute("SELECT COUNT(*) AS n FROM applications").fetchone()
            return int(row["n"])

        async with self._lock:
            return await asyncio.to_thread(_count)
