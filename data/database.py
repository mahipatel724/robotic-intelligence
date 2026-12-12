
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).parent / "robotics.db"


def connect():

    conn = sqlite3.connect(DB_PATH, timeout=30)

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def initialize_database():

    conn = connect()

    try:

        conn.execute("BEGIN")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS experiments (
                experiment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                random_seed INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS trials (
                trial_id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id TEXT NOT NULL,
                control_method TEXT NOT NULL,
                confidence REAL,
                success INTEGER NOT NULL,
                duration_seconds REAL,
                data_source TEXT NOT NULL,
                timestamp TEXT,
                experiment_id INTEGER,
                FOREIGN KEY (experiment_id)
                    REFERENCES experiments(experiment_id)
            )
        """)

        columns = [
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(trials)"
            )
        ]

        if "experiment_id" not in columns:

            conn.execute("""
                ALTER TABLE trials
                ADD COLUMN experiment_id INTEGER
                REFERENCES experiments(experiment_id)
            """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                trial_id INTEGER NOT NULL,
                stage TEXT,
                status TEXT,
                duration_seconds REAL,
                timestamp REAL,
                FOREIGN KEY (trial_id)
                    REFERENCES trials(trial_id)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_trials_experiment
            ON trials(experiment_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_trial
            ON events(trial_id)
        """)

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


def save_trial(
    command,
    success,
    telemetry,
    experiment_id=None,
    data_source="manual_mock"
):

    conn = connect()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO trials (
                object_id,
                control_method,
                confidence,
                success,
                duration_seconds,
                data_source,
                timestamp,
                experiment_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            command.object_id,
            command.control_method,
            command.confidence,
            int(success),
            telemetry.total_duration(),
            data_source,
            datetime.now(timezone.utc).isoformat(),
            experiment_id
        ))

        trial_id = cursor.lastrowid

        for event in telemetry.get_events():

            cursor.execute("""
                INSERT INTO events (
                    trial_id,
                    stage,
                    status,
                    duration_seconds,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                trial_id,
                event["stage"],
                event["status"],
                event["duration_seconds"],
                event["timestamp"]
            ))

        conn.commit()

        return trial_id

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


def create_experiment(name, description, random_seed):

    conn = connect()

    try:

        cursor = conn.execute("""
            INSERT INTO experiments (
                name,
                description,
                random_seed
            )
            VALUES (?, ?, ?)
        """, (
            name,
            description,
            random_seed
        ))

        experiment_id = cursor.lastrowid

        conn.commit()

        return experiment_id

    finally:

        conn.close()


def load_experiments():

    conn = connect()

    try:

        rows = conn.execute("""
            SELECT
                experiment_id,
                name,
                description,
                random_seed,
                created_at
            FROM experiments
            ORDER BY experiment_id
        """).fetchall()

        return rows

    finally:

        conn.close()


if __name__ == "__main__":

    initialize_database()

    print("Database initialized successfully!")
