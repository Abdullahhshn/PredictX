import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

WINDOW_FEATURE_KEYS = [
    "temp_mean",
    "vib_mean",
    "rpm_mean",
    "curr_mean",
    "temp_trend",
    "vib_trend",
    "curr_trend",
]


class AnomalyDetector:
    def __init__(self, contamination=0.05, random_state=42):
        self.scaler = StandardScaler()
        self.model = IsolationForest(
            n_estimators=150,
            contamination=contamination,
            random_state=random_state,
        )
        self._fit_baseline(random_state=random_state)

    def _fit_baseline(self, n_samples=600, random_state=42):
        rng = np.random.default_rng(random_state)
        temp_mean = rng.normal(62.0, 1.4, n_samples)
        vib_mean = np.clip(rng.normal(1.8, 0.2, n_samples), 0.3, None)
        rpm_mean = rng.normal(1480.0, 10.0, n_samples)
        curr_mean = np.clip(rng.normal(11.5, 0.45, n_samples), 1.0, None)

        # Normal çalışmada eğilimler sıfıra yakındır
        temp_trend = rng.normal(0.0, 0.05, n_samples)
        vib_trend = rng.normal(0.0, 0.015, n_samples)
        curr_trend = rng.normal(0.0, 0.03, n_samples)

        X_train = np.column_stack([
            temp_mean, vib_mean, rpm_mean, curr_mean,
            temp_trend, vib_trend, curr_trend,
        ])
        X_scaled = self.scaler.fit_transform(X_train)
        self.model.fit(X_scaled)

    def predict(self, features: dict) -> dict:
        x = np.array([[float(features.get(k, 0.0)) for k in WINDOW_FEATURE_KEYS]], dtype=float)
        x_scaled = self.scaler.transform(x)

        score = float(self.model.decision_function(x_scaled)[0])
        pred = int(self.model.predict(x_scaled)[0])  # 1: normal, -1: anomaly

        t_mean = float(features.get("temp_mean", 0.0))
        v_mean = float(features.get("vib_mean", 0.0))
        t_trend = float(features.get("temp_trend", 0.0))
        v_trend = float(features.get("vib_trend", 0.0))

        # Pozitif bozulma eğilimi erken uyarıyı destekler
        rising_stress = (v_trend > 0.08 and v_mean >= 2.4) or (t_trend > 0.35 and t_mean >= 70.0)

        if pred == -1 and (t_mean >= 85.0 or v_mean >= 5.0 or score < -0.12):
            status = "ANOMALY"
        elif pred == -1 or t_mean >= 76.0 or v_mean >= 3.5 or rising_stress or score < -0.02:
            status = "WARNING"
        else:
            status = "NORMAL"

        trend_bonus = max(0.0, v_trend * 120.0) + max(0.0, t_trend * 25.0)
        risk_score = int(np.clip((0.12 - score) * 300 + trend_bonus, 2, 99))
        if status == "NORMAL":
            risk_score = min(risk_score, 25)

        return {
            "status": status,
            "score": round(score, 4),
            "risk_score": risk_score,
        }