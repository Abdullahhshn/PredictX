import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler

WINDOW_FEATURE_KEYS = [
    "temp_mean",
    "vib_mean",
    "rpm_mean",
    "curr_mean",
    "runtime_hours",
    "temp_trend",
    "vib_trend",
    "curr_trend",
]

FAULT_CLASSES = [
    "Normal",
    "Bearing Wear",
    "Thermal Overload",
    "Electrical / Load Fault",
]


class FailureAndRulPredictor:
    def __init__(self, random_state=42):
        self.scaler = StandardScaler()
        self.clf = RandomForestClassifier(
            n_estimators=120,
            random_state=random_state,
        )
        self.reg = RandomForestRegressor(
            n_estimators=120,
            random_state=random_state,
        )
        self._fit_synthetic_models(random_state=random_state)

    def _fit_synthetic_models(self, n_per_class=250, random_state=42):
        rng = np.random.default_rng(random_state)

        # 0: Normal (düşük eğilim, kararlı değerler)
        tm0 = rng.normal(62.0, 1.4, n_per_class)
        vm0 = np.clip(rng.normal(1.8, 0.2, n_per_class), 0.3, None)
        rm0 = rng.normal(1480.0, 10.0, n_per_class)
        cm0 = np.clip(rng.normal(11.5, 0.45, n_per_class), 1.0, None)
        h0 = rng.uniform(500.0, 2200.0, n_per_class)
        tt0 = rng.normal(0.0, 0.04, n_per_class)
        vt0 = rng.normal(0.0, 0.015, n_per_class)
        ct0 = rng.normal(0.0, 0.025, n_per_class)
        y_cls0 = np.zeros(n_per_class, dtype=int)
        y_rul0 = np.clip(2600.0 - (h0 - 500.0) * 0.85 + rng.normal(0, 75, n_per_class), 450.0, 2500.0)

        # 1: Bearing Wear (yüksek ortalama titreşim + artan titreşim eğilimi)
        tm1 = rng.normal(72.0, 2.5, n_per_class)
        vm1 = np.clip(rng.normal(5.2, 0.6, n_per_class), 3.2, None)
        rm1 = rng.normal(1430.0, 20.0, n_per_class)
        cm1 = np.clip(rng.normal(13.8, 0.7, n_per_class), 2.0, None)
        h1 = rng.uniform(1200.0, 3800.0, n_per_class)
        tt1 = rng.normal(0.15, 0.12, n_per_class)
        vt1 = np.clip(rng.normal(0.18, 0.08, n_per_class), -0.05, None)
        ct1 = rng.normal(0.08, 0.06, n_per_class)
        y_cls1 = np.ones(n_per_class, dtype=int)
        y_rul1 = np.clip(
            650.0 - (vm1 - 3.2) * 130.0 - np.maximum(0.0, vt1) * 350.0 + rng.normal(0, 40, n_per_class),
            25.0, 800.0
        )

        # 2: Thermal Overload (yüksek sıcaklık ortalaması + ısınma eğilimi)
        tm2 = rng.normal(92.0, 3.0, n_per_class)
        vm2 = np.clip(rng.normal(2.7, 0.4, n_per_class), 0.5, None)
        rm2 = rng.normal(1450.0, 18.0, n_per_class)
        cm2 = np.clip(rng.normal(15.2, 1.0, n_per_class), 2.0, None)
        h2 = rng.uniform(1000.0, 4000.0, n_per_class)
        tt2 = np.clip(rng.normal(0.45, 0.2, n_per_class), -0.1, None)
        vt2 = rng.normal(0.04, 0.04, n_per_class)
        ct2 = rng.normal(0.12, 0.08, n_per_class)
        y_cls2 = np.full(n_per_class, 2, dtype=int)
        y_rul2 = np.clip(
            520.0 - (tm2 - 80.0) * 25.0 - np.maximum(0.0, tt2) * 140.0 + rng.normal(0, 38, n_per_class),
            20.0, 700.0
        )

        # 3: Electrical / Load Fault (yüksek akım + RPM düşüşü)
        tm3 = rng.normal(84.0, 3.2, n_per_class)
        vm3 = np.clip(rng.normal(4.3, 0.55, n_per_class), 0.8, None)
        rm3 = rng.normal(1340.0, 28.0, n_per_class)
        cm3 = np.clip(rng.normal(19.5, 1.1, n_per_class), 5.0, None)
        h3 = rng.uniform(1500.0, 4200.0, n_per_class)
        tt3 = rng.normal(0.25, 0.15, n_per_class)
        vt3 = rng.normal(0.10, 0.07, n_per_class)
        ct3 = np.clip(rng.normal(0.25, 0.12, n_per_class), -0.05, None)
        y_cls3 = np.full(n_per_class, 3, dtype=int)
        y_rul3 = np.clip(
            420.0 - (cm3 - 15.0) * 50.0 - np.maximum(0.0, ct3) * 160.0 + rng.normal(0, 35, n_per_class),
            15.0, 600.0
        )

        X = np.vstack([
            np.column_stack([tm0, vm0, rm0, cm0, h0, tt0, vt0, ct0]),
            np.column_stack([tm1, vm1, rm1, cm1, h1, tt1, vt1, ct1]),
            np.column_stack([tm2, vm2, rm2, cm2, h2, tt2, vt2, ct2]),
            np.column_stack([tm3, vm3, rm3, cm3, h3, tt3, vt3, ct3]),
        ])
        y_cls = np.concatenate([y_cls0, y_cls1, y_cls2, y_cls3])
        y_rul = np.concatenate([y_rul0, y_rul1, y_rul2, y_rul3])

        X_scaled = self.scaler.fit_transform(X)
        self.clf.fit(X_scaled, y_cls)
        self.reg.fit(X_scaled, y_rul)

    def predict(self, features: dict) -> dict:
        x = np.array([[float(features.get(k, 0.0)) for k in WINDOW_FEATURE_KEYS]], dtype=float)
        x_scaled = self.scaler.transform(x)

        cls_idx = int(self.clf.predict(x_scaled)[0])
        probs = self.clf.predict_proba(x_scaled)[0]
        confidence = round(float(probs[cls_idx]) * 100.0, 1)
        rul_hours = round(max(5.0, float(self.reg.predict(x_scaled)[0])), 1)

        return {
            "fault_class": FAULT_CLASSES[cls_idx],
            "confidence": confidence,
            "rul_hours": rul_hours,
        }