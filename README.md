# PredictX — Industrial Predictive Maintenance

**PredictX**, elektrik motoru telemetri verilerini izlemek, pencere tabanlı özellik çıkarımı ile anomali tespiti yapmak, olası arıza sınıflarını öngörmek ve kalan faydalı ömür (**RUL**) tahmini üretmek için **PySide6** (açık tema) ve **scikit-learn** ile geliştirilmiş modüler bir masaüstü uygulamasıdır.

## Öne Çıkan Özellikler

* **Sensör Simülatörü & Harici CSV Oynatıcı (`core/simulator.py`, `core/dataset_loader.py`):** Sıcaklık (°C), titreşim (mm/s), RPM, akım (A) ve çalışma saati verilerini `normal`, `degrading` ve `fault` senaryolarıyla üretir veya dışarıdan yüklenen CSV veri setlerini satır satır oynatır.
* **MQTT Telemetri Köprüsü (`core/mqtt_client.py`):** `paho-mqtt` üzerinden `predictx/motors/<motor_id>/telemetry` konusuna veri yayınlar/dinler; yerel broker olmadığında arayüzü kilitlemeden devam eder.
* **Kayan Pencere Özellik Çıkarımı (`core/window_features.py`):** Son $N$ okumanın ortalamasını ve doğrusal regresyon eğimini (trend) çıkarır.
* **Anomali Tespiti, Arıza Sınıfı & RUL (`core/detector.py`, `core/predictor.py`):** `IsolationForest` ile `NORMAL` / `WARNING` / `ANOMALY` durumunu ve risk skorunu üretir; `RandomForestClassifier` ile arıza sınıfını ve `RandomForestRegressor` ile kalan faydalı ömrü (saat) tahmin eder.
* **SQLite Alarm & Bakım Geçmişi (`core/database.py`):** Telemetri kayıtlarını, uyarı/anomali alarmlarını ve operatör bakım kayıtlarını kalıcı olarak saklar.
* **Açık Tema Arayüz & Canlı Trendler (`ui/main_window.py`, `ui/styles.py`):** `Matplotlib` sıcaklık/titreşim grafikleri, metrik kartları ve sekmeli geçmiş görünümleri sunar.

## Kurulum ve Çalıştırma

```bash
pip install -r requirements.txt
python main.py