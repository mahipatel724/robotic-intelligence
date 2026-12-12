
from data.database import connect


def migrate():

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

        # Identify our original synthetic experiment

        conn.execute("""
            INSERT OR IGNORE INTO experiments
                (name, description, random_seed)
            VALUES (?, ?, ?)
        """, (
            "Baseline Retrieval Experiment",
            "300 synthetic trials across six conditions",
            42
        ))

        experiment_id = conn.execute("""
            SELECT experiment_id
            FROM experiments
            WHERE name = ?
        """, (
            "Baseline Retrieval Experiment",
        )).fetchone()[0]

        # Verify the original batch before relabeling

        conditions = conn.execute("""
            SELECT object_id, control_method, COUNT(*)
            FROM trials
            WHERE trial_id BETWEEN 3 AND 302
            GROUP BY object_id, control_method
        """).fetchall()

        expected = {
            (obj, method, 50)
            for obj in ["bottle", "remote", "medication"]
            for method in ["button", "mock_p300"]
        }

        if set(conditions) != expected:
            raise ValueError(
                "Original experiment does not match "
                "expected conditions. Migration stopped."
            )

        conn.execute("""
            UPDATE trials
            SET experiment_id = ?,
                data_source = 'synthetic'
            WHERE trial_id BETWEEN 3 AND 302
        """, (experiment_id,))

        # Label the four known manual trials

        conn.execute("""
            UPDATE trials
            SET data_source = 'manual_mock'
            WHERE trial_id IN (1, 2, 303, 304)
              AND experiment_id IS NULL
              AND data_source = 'mock'
        """)

        conn.commit()

        print("Database migration completed.")

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


if __name__ == "__main__":
    migrate()
