"""SQLite storage layer for tasks.

Keeping storage separate from the MCP server makes the code easy to test
and easy to swap later (for Postgres, a REST API, Notion, etc.).
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

PRIORITIES = ("low", "medium", "high")
STATUSES = ("all", "pending", "done")

DEFAULT_DB_PATH = Path(
    os.environ.get("TASK_MCP_DB", Path.home() / ".task_mcp" / "tasks.db")
)


@dataclass
class Task:
    id: int
    title: str
    priority: str
    due_date: str | None
    done: bool
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)

    def pretty(self) -> str:
        box = "✅" if self.done else "⬜"
        due = f" (due {self.due_date})" if self.due_date else ""
        return f"{box} #{self.id} [{self.priority}] {self.title}{due}"


class TaskStore:
    """A tiny task database backed by SQLite (built into Python)."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        db_path = str(db_path)
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT    NOT NULL,
                priority   TEXT    NOT NULL DEFAULT 'medium',
                due_date   TEXT,
                done       INTEGER NOT NULL DEFAULT 0,
                created_at TEXT    NOT NULL
            )
            """
        )
        self.conn.commit()

    # ---------- helpers ----------
    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        return Task(
            id=row["id"],
            title=row["title"],
            priority=row["priority"],
            due_date=row["due_date"],
            done=bool(row["done"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _validate(title: str, priority: str, due_date: str | None) -> None:
        if not title or not title.strip():
            raise ValueError("Task title cannot be empty.")
        if priority not in PRIORITIES:
            raise ValueError(f"Priority must be one of {', '.join(PRIORITIES)}.")
        if due_date:
            try:
                date.fromisoformat(due_date)
            except ValueError as exc:
                raise ValueError("due_date must look like YYYY-MM-DD.") from exc

    # ---------- CRUD ----------
    def add(self, title: str, priority: str = "medium", due_date: str | None = None) -> Task:
        priority = priority.lower().strip()
        self._validate(title, priority, due_date)
        cur = self.conn.execute(
            "INSERT INTO tasks (title, priority, due_date, created_at) VALUES (?, ?, ?, ?)",
            (title.strip(), priority, due_date, datetime.now().isoformat(timespec="seconds")),
        )
        self.conn.commit()
        return self.get(cur.lastrowid)  # type: ignore[return-value]

    def get(self, task_id: int) -> Task | None:
        row = self.conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return self._row_to_task(row) if row else None

    def list(self, status: str = "all") -> list[Task]:
        if status not in STATUSES:
            raise ValueError(f"status must be one of {', '.join(STATUSES)}.")
        sql = "SELECT * FROM tasks"
        if status == "pending":
            sql += " WHERE done = 0"
        elif status == "done":
            sql += " WHERE done = 1"
        # high priority first, then earliest due date, then oldest
        sql += """ ORDER BY
                    CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,
                    due_date IS NULL, due_date, id"""
        return [self._row_to_task(r) for r in self.conn.execute(sql).fetchall()]

    def search(self, query: str) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE title LIKE ? ORDER BY id", (f"%{query}%",)
        ).fetchall()
        return [self._row_to_task(r) for r in rows]

    def complete(self, task_id: int) -> Task | None:
        self.conn.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
        self.conn.commit()
        return self.get(task_id)

    def delete(self, task_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def stats(self) -> dict:
        tasks = self.list("all")
        today = date.today().isoformat()
        return {
            "total": len(tasks),
            "done": sum(t.done for t in tasks),
            "pending": sum(not t.done for t in tasks),
            "high_priority_pending": sum(t.priority == "high" and not t.done for t in tasks),
            "overdue": sum(bool(t.due_date) and t.due_date < today and not t.done for t in tasks),
        }
