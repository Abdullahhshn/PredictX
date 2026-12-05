import sqlite3
from datetime import datetime


class PredictXDatabase:
    def __init__(self, db_path="predictx.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at TEXT NOT NULL,
                    motor_id TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    temperature REAL,
                    vibration REAL,
                    rpm REAL,
                    current REAL,
                    runtime_hours REAL,
                    risk_score INTEGER,
                    status TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    motor_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    risk_score INTEGER,
                    message TEXT NOT NULL,
                    acknowledged INTEGER DEFAULT 0
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS maintenance_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    performed_at TEXT NOT NULL,
                    motor_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    notes TEXT
                )
            """)
            conn.commit()

    def log_telemetry(self, sample: dict, detection: dict):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        motor_id = sample.get("motor_id", "MTR-01")
        status = detection.get("status", "NORMAL")
        risk_score = int(detection.get("risk_score", 0))

        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO telemetry_logs (
                    recorded_at, motor_id, mode, temperature, vibration,
                    rpm, current, runtime_hours, risk_score, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                now_str,
                motor_id,
                sample.get("mode", "normal"),
                float(sample.get("temperature", 0.0)),
                float(sample.get("vibration", 0.0)),
                float(sample.get("rpm", 0.0)),
                float(sample.get("current", 0.0)),
                float(sample.get("runtime_hours", 0.0)),
                risk_score,
                status,
            ))

            if status in ("WARNING", "ANOMALY"):
                msg = (
                    f"{status}: Sıcaklık {sample.get('temperature')}°C, "
                    f"Titreşim {sample.get('vibration')} mm/s, Akım {sample.get('current')}A"
                )
                cur.execute("""
                    INSERT INTO alerts (created_at, motor_id, severity, risk_score, message)
                    VALUES (?, ?, ?, ?, ?)
                """, (now_str, motor_id, status, risk_score, msg))

            conn.commit()

    def add_maintenance_record(self, motor_id: str, action_type: str, notes: str):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO maintenance_logs (performed_at, motor_id, action_type, notes)
                VALUES (?, ?, ?, ?)
            """, (now_str, motor_id, action_type, notes))
            conn.commit()

    def fetch_recent_alerts(self, limit=200):
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, created_at, motor_id, severity, risk_score, message
                FROM alerts
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
            return cur.fetchall()

    def fetch_maintenance_logs(self, limit=200):
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, performed_at, motor_id, action_type, notes
                FROM maintenance_logs
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
            return cur.fetchall()