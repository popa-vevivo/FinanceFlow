"""SQLite connection lifecycle and schema creation."""

import sqlite3
from pathlib import Path

from financeflow.domain.errors import RepositoryError

_SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    kind  TEXT NOT NULL CHECK (kind IN ('income', 'expense')),
    color TEXT NOT NULL,
    UNIQUE (name, kind)
);

CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    kind         TEXT NOT NULL CHECK (kind IN ('income', 'expense')),
    amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
    category_id  INTEGER NOT NULL REFERENCES categories (id),
    occurred_on  TEXT NOT NULL,
    note         TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_transactions_occurred_on
    ON transactions (occurred_on);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS savings_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    target_minor INTEGER NOT NULL CHECK (target_minor > 0),
    created_on TEXT NOT NULL,
    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0,1))
);
CREATE TABLE IF NOT EXISTS goal_transfers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id INTEGER NOT NULL REFERENCES savings_goals(id) ON DELETE RESTRICT,
    amount_minor INTEGER NOT NULL CHECK (amount_minor != 0),
    occurred_on TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_goal_transfers_goal ON goal_transfers(goal_id);
"""


class Database:
    """Owns the single SQLite connection used by the application."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._connection: sqlite3.Connection | None = None

    @property
    def connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RepositoryError("База данных не инициализирована.")
        return self._connection

    def initialize(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self._path, timeout=10)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            version = connection.execute('PRAGMA user_version').fetchone()[0]
            if version > 2:
                connection.close()
                raise RepositoryError('Database was created by a newer FinanceFlow version.')
            has_old_ledger = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='transactions'").fetchone()
            if has_old_ledger and version < 2:
                backup_path = self._path.with_name(self._path.stem + '.before-v2.db')
                if not backup_path.exists():
                    backup = sqlite3.connect(backup_path)
                    try:
                        connection.backup(backup)
                    finally:
                        backup.close()
            with connection:
                connection.executescript(_SCHEMA)
                connection.execute('PRAGMA user_version=2')
        except (OSError, sqlite3.Error) as error:
            if 'connection' in locals():
                connection.close()
            raise RepositoryError(
                f"Не удалось открыть базу данных ({self._path}): {error}"
            ) from error
        self._connection = connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
