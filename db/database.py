import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "bot_data.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def initialize_database():
    with open(Path(__file__).parent / "schema.sql", "r", encoding="utf-8") as f:
        schema = f.read()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript(schema)
    conn.commit()
    conn.close()