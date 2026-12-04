import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

from config import BATAS_BAHAYA_CM, BATAS_WASPADA_CM, DB_PATH, TINGGI_SENSOR_CM


@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _sekarang():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init_db():
    with _db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waktu TEXT NOT NULL,
                jarak_cm REAL NOT NULL,
                tinggi_cm REAL NOT NULL,
                status TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waktu TEXT NOT NULL,
                status TEXT NOT NULL,
                pesan TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                kunci TEXT PRIMARY KEY,
                nilai REAL NOT NULL
            )
        """)
        defaults = {
            "tinggi_sensor_cm": TINGGI_SENSOR_CM,
            "batas_waspada_cm": BATAS_WASPADA_CM,
            "batas_bahaya_cm": BATAS_BAHAYA_CM,
        }
        for k, v in defaults.items():
            conn.execute("INSERT OR IGNORE INTO settings(kunci, nilai) VALUES (?, ?)", (k, v))


def simpan_reading(jarak_cm, tinggi_cm, status):
    with _db() as conn:
        conn.execute(
            "INSERT INTO readings(waktu, jarak_cm, tinggi_cm, status) VALUES (?, ?, ?, ?)",
            (_sekarang(), round(jarak_cm, 2), round(tinggi_cm, 2), status),
        )


def simpan_alert(status, pesan):
    with _db() as conn:
        conn.execute(
            "INSERT INTO alerts(waktu, status, pesan) VALUES (?, ?, ?)",
            (_sekarang(), status, pesan),
        )


def ambil_riwayat(rentang="1h"):
    delta = {"1h": timedelta(hours=1), "24h": timedelta(hours=24), "7d": timedelta(days=7)}
    batas = (datetime.now() - delta.get(rentang, timedelta(hours=1))).strftime("%Y-%m-%d %H:%M:%S")
    with _db() as conn:
        rows = conn.execute(
            "SELECT waktu, jarak_cm, tinggi_cm, status FROM readings WHERE waktu >= ? ORDER BY id ASC",
            (batas,),
        ).fetchall()
    return [dict(r) for r in rows]


def ambil_alerts(limit=25):
    with _db() as conn:
        rows = conn.execute(
            "SELECT id, waktu, status, pesan FROM alerts ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def ambil_settings():
    with _db() as conn:
        rows = conn.execute("SELECT kunci, nilai FROM settings").fetchall()
    return {r["kunci"]: float(r["nilai"]) for r in rows}


def update_settings(tinggi_sensor, waspada, bahaya):
    with _db() as conn:
        for k, v in [
            ("tinggi_sensor_cm", float(tinggi_sensor)),
            ("batas_waspada_cm", float(waspada)),
            ("batas_bahaya_cm", float(bahaya)),
        ]:
            conn.execute("REPLACE INTO settings(kunci, nilai) VALUES (?, ?)", (k, v))
