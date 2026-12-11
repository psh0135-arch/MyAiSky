import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "weather_logs.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS weather_logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature REAL,
                humidity    REAL,
                wind_speed  REAL,
                condition   TEXT,
                location    TEXT,
                timestamp   TEXT NOT NULL
            )
        """)
        conn.commit()


def insert_weather(temperature, humidity, wind_speed, condition, location):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """INSERT INTO weather_logs
               (temperature, humidity, wind_speed, condition, location, timestamp)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (temperature, humidity, wind_speed, condition, location,
             datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()


def get_recent_logs(limit: int = 50):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM weather_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]
