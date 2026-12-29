"""Restore the sample database, and print how many invoices customer 1 has."""
import shutil
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent


def reset() -> int:
    shutil.copy(HERE / "data" / "chinook.db", HERE / "chinook.db")
    return count()


def count() -> int:
    connection = sqlite3.connect(HERE / "chinook.db")
    try:
        return connection.execute("SELECT COUNT(*) FROM Invoice WHERE CustomerId = 1").fetchone()[0]
    finally:
        connection.close()


if __name__ == "__main__":
    print(f"The database is restored. Customer 1 has {reset()} invoices.")
