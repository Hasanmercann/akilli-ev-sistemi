import logging
import json
from .base import BaseDevice, DeviceState

logger = logging.getLogger(__name__)


class MQTTDevice(BaseDevice):
    """
    MQTT protokolü üzerinden kontrol edilen cihaz.
    Tasmota, ESPHome, Zigbee2MQTT vb. uyumlu.
    config.yaml → mqtt.enabled: true olmalı.
    """

    def __init__(self, config: dict, mqtt_client=None):
        super().__init__(config)
        self.topic_prefix = config.get("topic_prefix", "ev/")
        self.command_topic = f"{self.topic_prefix}{self.id}/set"
        self.state_topic = f"{self.topic_prefix}{self.id}/state"
        self._client = mqtt_client

    def _publish(self, payload: str):
        if self._client and self._client.is_connected():
            self._client.publish(self.command_topic, payload)
            logger.debug(f"MQTT → {self.command_topic}: {payload}")
        else:
            logger.warning(f"MQTT bağlantısı yok, komut gönderilemedi: {self.name}")

    def turn_on(self) -> None:
        self._publish("ON")
        self._state.is_on = True

    def turn_off(self) -> None:
        self._publish("OFF")
        self._state.is_on = False

    def get_state(self) -> DeviceState:
        return self._state

    def on_state_message(self, payload: str):
        """MQTT state topic'ten gelen mesajı işler."""
        payload = payload.strip().upper()
        if payload in ("ON", "1", "TRUE"):
            self._state.is_on = True
        elif payload in ("OFF", "0", "FALSE"):
            self._state.is_on = False
        else:
            try:
                data = json.loads(payload)
                self._state.is_on = data.get("state", "OFF").upper() == "ON"
                self._state.value = data.get("brightness") or data.get("temperature")
            except json.JSONDecodeError:
                pass
