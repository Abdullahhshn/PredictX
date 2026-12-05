import json
from PySide6.QtCore import QObject, Signal
import paho.mqtt.client as mqtt


class MqttTelemetryBridge(QObject):
    telemetry_received = Signal(dict)
    status_changed = Signal(str)

    def __init__(self, broker="localhost", port=1883, topic="predictx/motors/+/telemetry"):
        super().__init__()
        self.broker = broker
        self.port = port
        self.topic = topic
        self.connected = False

        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            self.connected = True
            self.status_changed.emit(f"MQTT Bağlı ({self.broker}:{self.port})")
            client.subscribe(self.topic)
        else:
            self.connected = False
            self.status_changed.emit(f"MQTT Bağlantı Hatası: {reason_code}")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected = False
        self.status_changed.emit("MQTT Bağlantısı Kapalı")

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            self.telemetry_received.emit(payload)
        except Exception:
            pass

    def connect_async(self):
        try:
            self.client.connect_async(self.broker, self.port, keepalive=30)
            self.client.loop_start()
        except Exception as e:
            self.connected = False
            self.status_changed.emit(f"MQTT Yerel Mod (Broker yok: {e})")

    def publish_telemetry(self, data: dict):
        if self.connected:
            topic = f"predictx/motors/{data.get('motor_id', 'MTR-01')}/telemetry"
            self.client.publish(topic, json.dumps(data), qos=0)

    def disconnect(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            pass