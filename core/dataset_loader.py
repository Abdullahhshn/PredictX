from datetime import datetime
from pathlib import Path
import pandas as pd


REQUIRED_DEFAULTS = {
    "temperature": 62.0,
    "vibration": 1.8,
    "rpm": 1480.0,
    "current": 11.5,
    "runtime_hours": 1500.0,
}


class CsvDatasetPlayer:
    def __init__(self, motor_id="MTR-CSV"):
        self.motor_id = motor_id
        self.rows: list[dict] = []
        self.index = 0
        self.source_name = ""

    def load_csv(self, filepath: str) -> int:
        path = Path(filepath)
        df = pd.read_csv(path)
        df.columns = [str(c).strip().lower() for c in df.columns]

        aliases = {
            "temp": "temperature",
            "vib": "vibration",
            "speed": "rpm",
            "curr": "current",
            "hours": "runtime_hours",
            "cycle": "runtime_hours",
        }
        for src_col, target_col in aliases.items():
            if src_col in df.columns and target_col not in df.columns:
                df[target_col] = df[src_col]

        for col, default_val in REQUIRED_DEFAULTS.items():
            if col not in df.columns:
                df[col] = default_val
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default_val)

        parsed = []
        for _, r in df.iterrows():
            parsed.append({
                "timestamp": str(r["timestamp"]) if "timestamp" in df.columns else datetime.now().strftime("%H:%M:%S"),
                "motor_id": str(r["motor_id"]) if "motor_id" in df.columns else self.motor_id,
                "mode": "csv_dataset",
                "temperature": round(float(r["temperature"]), 2),
                "vibration": round(float(r["vibration"]), 2),
                "rpm": round(float(r["rpm"]), 1),
                "current": round(float(r["current"]), 2),
                "runtime_hours": round(float(r["runtime_hours"]), 2),
            })

        self.rows = parsed
        self.index = 0
        self.source_name = path.name
        return len(self.rows)

    def has_data(self) -> bool:
        return len(self.rows) > 0

    def next_sample(self) -> dict | None:
        if not self.rows:
            return None
        sample = self.rows[self.index]
        self.index = (self.index + 1) % len(self.rows)
        return sample