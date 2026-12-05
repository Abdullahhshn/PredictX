from collections import deque
import numpy as np

FEATURE_KEYS = ["temperature", "vibration", "rpm", "current", "runtime_hours"]


def compute_slope(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    x = np.arange(len(values), dtype=float)
    y = np.array(values, dtype=float)
    x_mean = x.mean()
    y_mean = y.mean()
    denom = np.sum((x - x_mean) ** 2)
    if denom == 0:
        return 0.0
    return float(np.sum((x - x_mean) * (y - y_mean)) / denom)


class RollingWindowTracker:
    def __init__(self, window_size: int = 10):
        self.window_size = max(3, int(window_size))
        self.buffers = {k: deque(maxlen=self.window_size) for k in FEATURE_KEYS}

    def push_and_extract(self, sample: dict) -> dict:
        for k in FEATURE_KEYS:
            self.buffers[k].append(float(sample.get(k, 0.0)))

        temps = list(self.buffers["temperature"])
        vibs = list(self.buffers["vibration"])
        rpms = list(self.buffers["rpm"])
        currs = list(self.buffers["current"])
        runtimes = list(self.buffers["runtime_hours"])

        temp_mean = float(np.mean(temps))
        vib_mean = float(np.mean(vibs))
        rpm_mean = float(np.mean(rpms))
        curr_mean = float(np.mean(currs))

        temp_trend = compute_slope(temps)
        vib_trend = compute_slope(vibs)
        curr_trend = compute_slope(currs)

        return {
            "temperature": temps[-1],
            "vibration": vibs[-1],
            "rpm": rpms[-1],
            "current": currs[-1],
            "runtime_hours": runtimes[-1],
            "temp_mean": temp_mean,
            "vib_mean": vib_mean,
            "rpm_mean": rpm_mean,
            "curr_mean": curr_mean,
            "temp_trend": temp_trend,
            "vib_trend": vib_trend,
            "curr_trend": curr_trend,
            "window_count": len(temps),
        }