from __future__ import annotations

import os
import sqlite3
import time

DB_PATH = os.getenv("APP_DB_PATH", "./data/app.db")

def _connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)

def init_db():
    with _connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            offer_key TEXT NOT NULL,
            cv_id TEXT NOT NULL,
            score INTEGER NOT NULL,
            sent_at INTEGER NOT NULL
        );
        """)
        con.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_notif
        ON notifications(user_email, offer_key, cv_id);
        """)
        con.commit()

def already_notified(user_email: str, offer_key: str, cv_id: str) -> bool:
    with _connect() as con:
        cur = con.execute(
            "SELECT 1 FROM notifications WHERE user_email=? AND offer_key=? AND cv_id=? LIMIT 1",
            (user_email, offer_key, cv_id),
        )
        return cur.fetchone() is not None

def save_notification(user_email: str, offer_key: str, cv_id: str, score: int):
    with _connect() as con:
        con.execute(
            "INSERT OR IGNORE INTO notifications(user_email, offer_key, cv_id, score, sent_at) VALUES (?,?,?,?,?)",
            (user_email, offer_key, cv_id, score, int(time.time())),
        )
        con.commit()
