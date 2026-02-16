from __future__ import annotations

import json
import re
import sqlite3

from agento_memento.models import MemoryCell, MemoryCellRecord, SceneSummary, utc_now_iso


class SQLiteMemoryStore:
    def __init__(
        self,
        db_path: str = ":memory:",
        *,
        check_same_thread: bool = True,
    ) -> None:
        self.db = sqlite3.connect(db_path, check_same_thread=check_same_thread)
        self.db.row_factory = sqlite3.Row
        self._fts_enabled = False
        self._init_schema()

    def _init_schema(self) -> None:
        self.db.execute(
            """
            CREATE TABLE IF NOT EXISTS mem_cells (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scene TEXT NOT NULL,
                cell_type TEXT NOT NULL,
                salience REAL NOT NULL,
                content_json TEXT NOT NULL,
                fingerprint TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(scene, fingerprint)
            )
            """
        )

        self.db.execute(
            """
            CREATE TABLE IF NOT EXISTS mem_scenes (
                scene TEXT PRIMARY KEY,
                summary TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                cell_count INTEGER NOT NULL DEFAULT 0
            )
            """
        )

        self.db.execute(
            """
            CREATE TABLE IF NOT EXISTS mem_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_mem_cells_scene_salience ON mem_cells(scene, salience DESC, id DESC)"
        )

        try:
            self.db.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS mem_cells_fts
                USING fts5(content, scene, cell_type, tokenize='porter')
                """
            )
            self._fts_enabled = True
        except sqlite3.OperationalError:
            self._fts_enabled = False

        self.db.commit()

    def insert_cells(self, cells: list[MemoryCell]) -> int:
        inserted = 0
        now = utc_now_iso()
        with self.db:
            for cell in cells:
                content_json = json.dumps(cell.content, sort_keys=True, ensure_ascii=True)
                cur = self.db.execute(
                    """
                    INSERT OR IGNORE INTO mem_cells
                    (scene, cell_type, salience, content_json, fingerprint, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cell.scene,
                        cell.cell_type,
                        cell.salience,
                        content_json,
                        cell.fingerprint,
                        now,
                    ),
                )

                if cur.rowcount == 0:
                    continue

                inserted += 1

                if self._fts_enabled:
                    self.db.execute(
                        "INSERT INTO mem_cells_fts(rowid, content, scene, cell_type) VALUES (?, ?, ?, ?)",
                        (cur.lastrowid, content_json, cell.scene, cell.cell_type),
                    )

        return inserted

    def search_cells(self, query: str, *, limit: int = 8) -> list[MemoryCellRecord]:
        rows: list[sqlite3.Row] = []

        tokens = self._tokenize(query)
        if self._fts_enabled and tokens:
            fts_query = " OR ".join(f'"{token}"' for token in tokens)
            rows = self.db.execute(
                """
                SELECT c.*
                FROM mem_cells_fts f
                JOIN mem_cells c ON c.id = f.rowid
                WHERE mem_cells_fts MATCH ?
                ORDER BY bm25(mem_cells_fts), c.salience DESC, c.id DESC
                LIMIT ?
                """,
                (fts_query, limit),
            ).fetchall()

        if not rows:
            rows = self.db.execute(
                """
                SELECT *
                FROM mem_cells
                ORDER BY salience DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [self._row_to_record(row) for row in rows]

    def cells_for_scene(self, scene: str, *, limit: int = 60) -> list[MemoryCellRecord]:
        rows = self.db.execute(
            """
            SELECT *
            FROM mem_cells
            WHERE scene = ?
            ORDER BY salience DESC, id DESC
            LIMIT ?
            """,
            (scene, limit),
        ).fetchall()

        return [self._row_to_record(row) for row in rows]

    def get_scene_summary(self, scene: str) -> SceneSummary | None:
        row = self.db.execute("SELECT * FROM mem_scenes WHERE scene = ?", (scene,)).fetchone()
        if row is None:
            return None
        return SceneSummary(
            scene=row["scene"],
            summary=row["summary"],
            updated_at=row["updated_at"],
            cell_count=row["cell_count"],
        )

    def upsert_scene_summary(self, scene: str, summary: str, *, cell_count: int) -> None:
        self.db.execute(
            """
            INSERT INTO mem_scenes(scene, summary, updated_at, cell_count)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(scene) DO UPDATE SET
                summary = excluded.summary,
                updated_at = excluded.updated_at,
                cell_count = excluded.cell_count
            """,
            (scene, summary, utc_now_iso(), cell_count),
        )
        self.db.commit()

    def list_scene_summaries(self, *, limit: int | None = None) -> list[SceneSummary]:
        if limit is None:
            rows = self.db.execute(
                """
                SELECT * FROM mem_scenes
                ORDER BY updated_at DESC
                """
            ).fetchall()
        else:
            rows = self.db.execute(
                """
                SELECT * FROM mem_scenes
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            SceneSummary(
                scene=row["scene"],
                summary=row["summary"],
                updated_at=row["updated_at"],
                cell_count=row["cell_count"],
            )
            for row in rows
        ]

    def get_global_summary(self) -> str:
        row = self.db.execute("SELECT value FROM mem_meta WHERE key = 'global_summary'").fetchone()
        return row["value"] if row else ""

    def set_global_summary(self, summary: str) -> None:
        self.db.execute(
            """
            INSERT INTO mem_meta(key, value, updated_at)
            VALUES ('global_summary', ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (summary, utc_now_iso()),
        )
        self.db.commit()

    def _tokenize(self, text: str) -> list[str]:
        tokens = re.findall(r"[A-Za-z0-9_]{2,}", text.lower())
        seen = set()
        out: list[str] = []
        for token in tokens:
            if token in seen:
                continue
            seen.add(token)
            out.append(token)
        return out

    def _row_to_record(self, row: sqlite3.Row) -> MemoryCellRecord:
        return MemoryCellRecord(
            id=row["id"],
            scene=row["scene"],
            cell_type=row["cell_type"],
            salience=float(row["salience"]),
            content=json.loads(row["content_json"]),
            fingerprint=row["fingerprint"],
            created_at=row["created_at"],
        )

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "SQLiteMemoryStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
