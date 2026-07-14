"""SQLite database helpers for Cartoon Image Generator 3D."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "cartoon_history.db"


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS generated_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_name TEXT NOT NULL,
                input_file TEXT NOT NULL,
                output_file TEXT NOT NULL,
                style TEXT NOT NULL,
                strength INTEGER NOT NULL,
                edge_strength INTEGER NOT NULL,
                colors INTEGER NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                processing_ms REAL NOT NULL,
                brightness REAL NOT NULL,
                contrast REAL NOT NULL,
                sharpness REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def add_record(original_name: str, input_file: str, output_file: str, metrics: Dict[str, Any]) -> int:
    init_db()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO generated_images (
                original_name, input_file, output_file, style, strength, edge_strength,
                colors, width, height, processing_ms, brightness, contrast, sharpness
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                original_name,
                input_file,
                output_file,
                metrics["style"],
                metrics["strength"],
                metrics["edge_strength"],
                metrics["colors"],
                metrics["width"],
                metrics["height"],
                metrics["processing_ms"],
                metrics["brightness"],
                metrics["contrast"],
                metrics["sharpness"],
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_records(limit: int = 50) -> List[Dict[str, Any]]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM generated_images
            ORDER BY datetime(created_at) DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_record(record_id: int) -> Optional[Dict[str, Any]]:
    init_db()
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM generated_images WHERE id = ?", (record_id,)).fetchone()
    return dict(row) if row else None


def delete_record(record_id: int) -> bool:
    init_db()
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM generated_images WHERE id = ?", (record_id,))
        conn.commit()
    return cursor.rowcount > 0


def summary_stats() -> Dict[str, Any]:
    init_db()
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) AS total FROM generated_images").fetchone()["total"]
        avg_time = conn.execute("SELECT AVG(processing_ms) AS avg_time FROM generated_images").fetchone()["avg_time"]
        styles = conn.execute(
            "SELECT style, COUNT(*) AS count FROM generated_images GROUP BY style ORDER BY count DESC"
        ).fetchall()
    return {
        "total": int(total or 0),
        "avg_time": round(float(avg_time or 0), 2),
        "styles": [dict(row) for row in styles],
    }
