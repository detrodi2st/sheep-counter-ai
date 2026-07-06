from pathlib import Path
import sqlite3


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "sheep_counter.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS processing_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                media_type TEXT NOT NULL DEFAULT 'image',
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                result_filename TEXT NOT NULL,
                sheep_count INTEGER NOT NULL,
                average_confidence REAL NOT NULL,
                processing_time_seconds REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(processing_history)"
            ).fetchall()
        }

        if "media_type" not in existing_columns:
            connection.execute(
                """
                ALTER TABLE processing_history
                ADD COLUMN media_type TEXT
                NOT NULL DEFAULT 'image'
                """
            )


def save_processing_result(
    media_type,
    original_filename,
    stored_filename,
    result_filename,
    sheep_count,
    average_confidence,
    processing_time_seconds,
):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO processing_history (
                media_type,
                original_filename,
                stored_filename,
                result_filename,
                sheep_count,
                average_confidence,
                processing_time_seconds
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                media_type,
                original_filename,
                stored_filename,
                result_filename,
                sheep_count,
                average_confidence,
                processing_time_seconds,
            ),
        )

        return cursor.lastrowid


def get_history(limit=50):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                media_type,
                original_filename,
                stored_filename,
                result_filename,
                sheep_count,
                average_confidence,
                processing_time_seconds,
                created_at
            FROM processing_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]