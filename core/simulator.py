import random
import time
from datetime import datetime


class MotorSensorSimulator:
    def __init__(self, motor_id="MTR-01", mode="normal", initial_runtime_hours=1240.0):
        self.motor_id = motor_id
        self.mode = mode
        self.runtime_hours = initial_runtime_hours
        self._tick = 0
        self._last_time = time.time()

    def set_mode(self, mode: str):
        if mode in ("normal", "degrading", "fault"):
            self.mode = mode

    def read_sample(self) -> dict:
        now = time.time()
        dt_hours = max((now - self._last_time) / 3600.0, 0.0005)
        self._last_time = now
        self.runtime_hours = round(self.runtime_hours + dt_hours, 4)
        self._tick += 1

        if self.mode == "normal":
            temperature = random.gauss(62.0, 1.8)
            vibration = max(0.3, random.gauss(1.8, 0.25))
            rpm = random.gauss(1480.0, 12.0)
            current = max(1.0, random.gauss(11.5, 0.6))
        elif self.mode == "degrading":
            drift = min(self._tick * 0.25, 22.0)
            temperature = random.gauss(68.0 + drift * 0.6, 2.5)
            vibration = max(0.5, random.gauss(2.6 + drift * 0.14, 0.45))
            rpm = random.gauss(1455.0 - drift * 1.2, 22.0)
            current = max(1.0, random.gauss(13.2 + drift * 0.18, 0.9))
        else:  # "fault"
            temperature = random.gauss(94.0, 4.0)
            vibration = max(1.0, random.gauss(6.8, 0.9))
            rpm = random.gauss(1360.0, 45.0)
            current = max(1.0, random.gauss(18.5, 1.5))

        return {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "motor_id": self.motor_id,
            "mode": self.mode,
            "temperature": round(temperature, 2),
            "vibration": round(vibration, 2),
            "rpm": round(rpm, 1),
            "current": round(current, 2),
            "runtime_hours": self.runtime_hours,
        }