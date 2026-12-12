
import pandas as pd
from data.database import connect


def load_trials():
    conn = connect()
    df = pd.read_sql_query("SELECT * FROM trials", conn)
    conn.close()
    return df


if __name__ == "__main__":

    df = load_trials()

    print("\n--- FIRST FIVE ROWS ---")
    print(df.head())

    print("\n--- DATASET DIMENSIONS ---")
    print(df.shape)

    print("\n--- DATA TYPES ---")
    print(df.dtypes)

    print("\n--- MISSING VALUES ---")
    print(df.isna().sum())

    print("\n--- SUMMARY STATISTICS ---")
    print(df.describe())

    print("\n--- SUCCESS RATE BY OBJECT ---")
    print(df.groupby("object_id")["success"].mean() * 100)

    print("\n--- SUCCESS RATE BY CONTROL METHOD ---")
    print(df.groupby("control_method")["success"].mean() * 100)

    print("\n--- AVERAGE EXECUTION DURATION ---")
    print(df.groupby("object_id")["duration_seconds"].mean())

    print("\n--- SUCCESSFUL TRIAL DURATION ---")
    successful = df[df["success"] == 1]
    print(successful.groupby("object_id")["duration_seconds"].mean())
