from collections import deque
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QLineEdit, QMessageBox, QFileDialog
)
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from core.simulator import MotorSensorSimulator
from core.dataset_loader import CsvDatasetPlayer
from core.window_features import RollingWindowTracker
from core.mqtt_client import MqttTelemetryBridge
from core.detector import AnomalyDetector
from core.predictor import FailureAndRulPredictor
from core.database import PredictXDatabase
from ui.styles import LIGHT_THEME_QSS


STATUS_COLORS = {
    "NORMAL": "#15803d",
    "WARNING": "#b45309",
    "ANOMALY": "#b91c1c",
}


class PredictXMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PredictX — Industrial Predictive Maintenance")
        self.resize(1380, 840)
        self.setStyleSheet(LIGHT_THEME_QSS)

        self.simulator = MotorSensorSimulator(motor_id="MTR-01", mode="normal")
        self.csv_player = CsvDatasetPlayer(motor_id="MTR-CSV")
        self.window_tracker = RollingWindowTracker(window_size=10)
        self.detector = AnomalyDetector()
        self.predictor = FailureAndRulPredictor()
        self.db = PredictXDatabase(db_path="predictx.db")
        self.mqtt = MqttTelemetryBridge()
        self.mqtt.status_changed.connect(self.on_mqtt_status)
        self.mqtt.connect_async()

        self.temp_history = deque(maxlen=50)
        self.vib_history = deque(maxlen=50)
        self.time_labels = deque(maxlen=50)

        self.init_ui()
        self.reload_alerts_table()
        self.reload_maintenance_table()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step_simulation)
        self.timer.start(1000)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # Üst kontrol çubuğu
        top = QHBoxLayout()
        title = QLabel("PredictX  |  Motor Telemetry & Predictive Maintenance")
        title.setStyleSheet("font-size: 17px; font-weight: 800; color: #0f172a;")
        top.addWidget(title)
        top.addStretch()

        self.mqtt_lbl = QLabel("MQTT: Bağlanıyor...")
        self.mqtt_lbl.setStyleSheet("color: #475569; font-weight: 600;")
        top.addWidget(self.mqtt_lbl)

        top.addWidget(QLabel("Kaynak:"))
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Simülasyon", "CSV Veri Seti"])
        top.addWidget(self.source_combo)

        self.load_csv_btn = QPushButton("CSV Yükle")
        self.load_csv_btn.clicked.connect(self.load_csv_file)
        top.addWidget(self.load_csv_btn)

        top.addWidget(QLabel("Senaryo:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["normal", "degrading", "fault"])
        self.mode_combo.currentTextChanged.connect(self.simulator.set_mode)
        top.addWidget(self.mode_combo)

        self.toggle_btn = QPushButton("Duraklat")
        self.toggle_btn.clicked.connect(self.toggle_timer)
        top.addWidget(self.toggle_btn)

        layout.addLayout(top)

        # Metrik ve ML tahmin kartları
        cards = QHBoxLayout()
        self.temp_val = self.make_card(cards, "Sıcaklık (°C)", "--")
        self.vib_val = self.make_card(cards, "Titreşim (mm/s)", "--")
        self.rpm_val = self.make_card(cards, "Hız (RPM)", "--")
        self.curr_val = self.make_card(cards, "Akım (A)", "--")
        self.status_val = self.make_card(cards, "Durum / Risk", "NORMAL (0%)")
        self.fault_val = self.make_card(cards, "Tahmini Sınıf", "Normal")
        self.rul_val = self.make_card(cards, "Kalan Ömür (RUL)", "-- sa")
        layout.addLayout(cards)

        # Matplotlib Trend Grafikleri (Sıcaklık & Titreşim)
        chart_frame = QFrame()
        chart_frame.setObjectName("Card")
        chart_layout = QVBoxLayout(chart_frame)
        chart_layout.setContentsMargins(8, 8, 8, 8)

        self.figure = Figure(figsize=(10, 2.5), dpi=100, facecolor="#ffffff")
        self.canvas = FigureCanvas(self.figure)
        self.ax_temp = self.figure.add_subplot(121)
        self.ax_vib = self.figure.add_subplot(122)
        self._style_axes()
        self.figure.tight_layout(pad=1.8)
        chart_layout.addWidget(self.canvas)
        layout.addWidget(chart_frame)

        # Sekmeli alt panel
        self.tabs = QTabWidget()
        self.tabs.currentChanged.connect(self.on_tab_changed)
        layout.addWidget(self.tabs)

        self._build_telemetry_tab()
        self._build_alerts_tab()
        self._build_maintenance_tab()

    def _style_axes(self):
        for ax, title, ylabel in [
            (self.ax_temp, "Sıcaklık Trendi", "°C"),
            (self.ax_vib, "Titreşim Trendi", "mm/s"),
        ]:
            ax.set_facecolor("#ffffff")
            ax.set_title(title, fontsize=10, fontweight="bold", color="#0f172a")
            ax.set_ylabel(ylabel, fontsize=9, color="#334155")
            ax.tick_params(axis="both", labelsize=8, colors="#475569")
            ax.grid(True, linestyle="--", alpha=0.35, color="#cbd5e1")
            for spine in ["top", "right"]:
                ax.spines[spine].set_visible(False)

    def _build_telemetry_tab(self):
        tab = QWidget()
        v = QVBoxLayout(tab)
        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "Saat", "Motor", "Sıcaklık (°C)", "Titreşim (mm/s)", "RPM", "Akım (A)",
            "Risk", "Durum", "Arıza Sınıfı", "RUL (sa)"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        v.addWidget(self.table)
        self.tabs.addTab(tab, "Canlı Okumalar")

    def _build_alerts_tab(self):
        tab = QWidget()
        v = QVBoxLayout(tab)

        bar = QHBoxLayout()
        refresh_btn = QPushButton("Alarmları Yenile")
        refresh_btn.clicked.connect(self.reload_alerts_table)
        bar.addWidget(refresh_btn)
        bar.addStretch()
        v.addLayout(bar)

        self.alerts_table = QTableWidget(0, 5)
        self.alerts_table.setHorizontalHeaderLabels(["Zaman", "Motor", "Seviye", "Risk", "Detay"])
        self.alerts_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.alerts_table.verticalHeader().setVisible(False)
        self.alerts_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.alerts_table.setAlternatingRowColors(True)
        v.addWidget(self.alerts_table)
        self.tabs.addTab(tab, "Alarm Geçmişi (SQLite)")

    def _build_maintenance_tab(self):
        tab = QWidget()
        v = QVBoxLayout(tab)

        form = QHBoxLayout()
        self.maint_type_combo = QComboBox()
        self.maint_type_combo.addItems(["Rulman Değişimi", "Yağlama / Bakım", "Hizalama & Balans", "Genel Kontrol"])
        form.addWidget(self.maint_type_combo)

        self.maint_notes_input = QLineEdit()
        self.maint_notes_input.setPlaceholderText("Bakım notu girin (örn: Ön rulman değişti, titreşim normale döndü)...")
        form.addWidget(self.maint_notes_input, stretch=3)

        save_btn = QPushButton("Bakım Kaydı Ekle")
        save_btn.clicked.connect(self.save_maintenance_log)
        form.addWidget(save_btn)
        v.addLayout(form)

        self.maint_table = QTableWidget(0, 4)
        self.maint_table.setHorizontalHeaderLabels(["Tarih / Saat", "Motor", "İşlem Türü", "Notlar"])
        self.maint_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.maint_table.verticalHeader().setVisible(False)
        self.maint_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.maint_table.setAlternatingRowColors(True)
        v.addWidget(self.maint_table)
        self.tabs.addTab(tab, "Bakım Geçmişi")

    def make_card(self, parent_layout, title, init_text):
        frame = QFrame()
        frame.setObjectName("Card")
        v = QVBoxLayout(frame)
        t = QLabel(title)
        t.setObjectName("CardTitle")
        val = QLabel(init_text)
        val.setObjectName("CardValue")
        v.addWidget(t)
        v.addWidget(val)
        parent_layout.addWidget(frame)
        return val

    def load_csv_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Sensör CSV Dosyası Seç", "", "CSV Dosyaları (*.csv);;Tüm Dosyalar (*)"
        )
        if not filepath:
            return
        try:
            count = self.csv_player.load_csv(filepath)
            if count == 0:
                QMessageBox.warning(self, "Boş Veri", "Seçilen CSV dosyasında satır bulunamadı.")
                return
            self.source_combo.setCurrentText("CSV Veri Seti")
            QMessageBox.information(
                self, "CSV Yüklendi", f"{self.csv_player.source_name} dosyasından {count} satır yüklendi."
            )
        except Exception as e:
            QMessageBox.critical(self, "CSV Okuma Hatası", f"Dosya okunamadı:\n{e}")

    def toggle_timer(self):
        if self.timer.isActive():
            self.timer.stop()
            self.toggle_btn.setText("Devam Et")
        else:
            self.timer.start(1000)
            self.toggle_btn.setText("Duraklat")

    def on_mqtt_status(self, msg):
        self.mqtt_lbl.setText(msg)

    def on_tab_changed(self, index):
        if index == 1:
            self.reload_alerts_table()
        elif index == 2:
            self.reload_maintenance_table()

    def update_charts(self, sample: dict):
        self.time_labels.append(sample["timestamp"])
        self.temp_history.append(sample["temperature"])
        self.vib_history.append(sample["vibration"])

        x = list(range(len(self.temp_history)))
        self.ax_temp.clear()
        self.ax_vib.clear()
        self._style_axes()

        self.ax_temp.plot(x, list(self.temp_history), color="#0284c7", linewidth=2)
        self.ax_vib.plot(x, list(self.vib_history), color="#d97706", linewidth=2)

        if len(x) > 1:
            step = max(1, len(x) // 5)
            ticks = x[::step]
            labels = [list(self.time_labels)[i] for i in ticks]
            self.ax_temp.set_xticks(ticks)
            self.ax_temp.set_xticklabels(labels)
            self.ax_vib.set_xticks(ticks)
            self.ax_vib.set_xticklabels(labels)

        self.figure.tight_layout(pad=1.8)
        self.canvas.draw_idle()

    def step_simulation(self):
        if self.source_combo.currentText() == "CSV Veri Seti" and self.csv_player.has_data():
            sample = self.csv_player.next_sample()
        else:
            if self.source_combo.currentText() == "CSV Veri Seti" and not self.csv_player.has_data():
                self.source_combo.setCurrentText("Simülasyon")
            sample = self.simulator.read_sample()

        if not sample:
            return

        self.mqtt.publish_telemetry(sample)
        features = self.window_tracker.push_and_extract(sample)
        result = self.detector.predict(features)
        pred_info = self.predictor.predict(features)
        self.db.log_telemetry(sample, result)

        self.temp_val.setText(f"{sample['temperature']:.1f} °C")
        self.vib_val.setText(f"{sample['vibration']:.2f} mm/s")
        self.rpm_val.setText(f"{sample['rpm']:.0f}")
        self.curr_val.setText(f"{sample['current']:.1f} A")

        status = result["status"]
        color = STATUS_COLORS.get(status, "#0f172a")
        self.status_val.setText(f"{status} ({result['risk_score']}%)")
        self.status_val.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {color};")

        fault_class = pred_info["fault_class"]
        rul_hours = pred_info["rul_hours"]
        self.fault_val.setText(fault_class)
        self.fault_val.setStyleSheet(
            f"font-size: 16px; font-weight: 800; color: {'#15803d' if fault_class == 'Normal' else '#b45309'};"
        )
        self.rul_val.setText(f"{rul_hours:.0f} sa")

        self.update_charts(sample)

        if self.table.rowCount() >= 200:
            self.table.removeRow(0)

        row = self.table.rowCount()
        self.table.insertRow(row)
        cells = [
            sample["timestamp"],
            sample["motor_id"],
            f"{sample['temperature']:.2f}",
            f"{sample['vibration']:.2f}",
            f"{sample['rpm']:.1f}",
            f"{sample['current']:.2f}",
            f"%{result['risk_score']}",
            status,
            f"{fault_class} (%{pred_info['confidence']:.0f})",
            f"{rul_hours:.1f}",
        ]
        for col, text in enumerate(cells):
            item = QTableWidgetItem(text)
            if col == 7:
                item.setForeground(QColor(color))
            self.table.setItem(row, col, item)

        self.table.scrollToBottom()

        if self.tabs.currentIndex() == 1 and status in ("WARNING", "ANOMALY"):
            self.reload_alerts_table()

    def reload_alerts_table(self):
        rows = self.db.fetch_recent_alerts(limit=200)
        self.alerts_table.setRowCount(len(rows))
        for r_idx, (_, created_at, motor_id, severity, risk_score, message) in enumerate(rows):
            vals = [created_at, motor_id, severity, f"%{risk_score}", message]
            color = QColor(STATUS_COLORS.get(severity, "#0f172a"))
            for c_idx, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                if c_idx == 2:
                    item.setForeground(color)
                self.alerts_table.setItem(r_idx, c_idx, item)

    def save_maintenance_log(self):
        notes = self.maint_notes_input.text().strip()
        if not notes:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen bakım notu girin.")
            return
        action_type = self.maint_type_combo.currentText()
        self.db.add_maintenance_record(self.simulator.motor_id, action_type, notes)
        self.maint_notes_input.clear()
        self.reload_maintenance_table()

    def reload_maintenance_table(self):
        rows = self.db.fetch_maintenance_logs(limit=200)
        self.maint_table.setRowCount(len(rows))
        for r_idx, (_, performed_at, motor_id, action_type, notes) in enumerate(rows):
            for c_idx, val in enumerate([performed_at, motor_id, action_type, notes]):
                self.maint_table.setItem(r_idx, c_idx, QTableWidgetItem(str(val)))

    def closeEvent(self, event):
        self.timer.stop()
        self.mqtt.disconnect()
        event.accept()