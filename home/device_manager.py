import logging
from typing import Dict, List, Optional
from .base import BaseDevice, DeviceState
from .gpio_device import GPIODevice, DummyDevice
from .mqtt_device import MQTTDevice

logger = logging.getLogger(__name__)


class DeviceManager:
    """
    Tüm ev cihazlarını yönetir.
    LLM komutlarını ayrıştırır ve ilgili cihaza yönlendirir.
    """

    # Doğal dil → komut eşleştirme
    ON_KEYWORDS = {"aç", "ac", "çalıştır", "yak", "aktif", "başlat", "kapat değil", "aç lütfen"}
    OFF_KEYWORDS = {"kapat", "söndür", "durdur", "deaktif", "pasif", "kapatabilir misin"}

    def __init__(self, devices_config: List[dict], mqtt_client=None):
        self._devices: Dict[str, BaseDevice] = {}
        for cfg in devices_config:
            device = self._create_device(cfg, mqtt_client)
            self._devices[cfg["id"]] = device
        logger.info(f"{len(self._devices)} cihaz yüklendi: {list(self._devices.keys())}")

    def _create_device(self, config: dict, mqtt_client=None) -> BaseDevice:
        interface = config.get("interface", "dummy")
        if interface == "gpio":
            return GPIODevice(config)
        elif interface == "mqtt":
            return MQTTDevice(config, mqtt_client)
        else:
            return DummyDevice(config)

    def get_device(self, device_id: str) -> Optional[BaseDevice]:
        return self._devices.get(device_id)

    def get_all_states(self) -> Dict[str, DeviceState]:
        return {did: d.get_state() for did, d in self._devices.items()}

    def device_list_description(self) -> str:
        """LLM system prompt için cihaz listesi."""
        lines = []
        for d in self._devices.values():
            lines.append(f"- {d.name} (id: {d.id}, tür: {d.device_type.value})")
        return "\n".join(lines) if lines else "Kayıtlı cihaz yok."

    def states_description(self) -> str:
        """LLM system prompt için cihaz durumları."""
        lines = []
        for d in self._devices.values():
            state = d.get_state()
            lines.append(f"- {d.name}: {state.to_description()}")
        return "\n".join(lines) if lines else "Durum bilgisi yok."

    def execute_command(self, device_id: str, action: str) -> str:
        """
        Cihaza komut gönderir.
        action: "aç" | "kapat" | "toggle"
        Başarı/hata mesajı döner.
        """
        device = self._devices.get(device_id)
        if device is None:
            # İsim ile de ara
            device = self._find_by_name(device_id)
        if device is None:
            return f"'{device_id}' adında cihaz bulunamadı."

        action_lower = action.lower().strip()
        if any(kw in action_lower for kw in self.ON_KEYWORDS):
            device.turn_on()
            return f"{device.name} açıldı."
        elif any(kw in action_lower for kw in self.OFF_KEYWORDS):
            device.turn_off()
            return f"{device.name} kapatıldı."
        elif action_lower == "toggle":
            device.toggle()
            state = device.get_state()
            return f"{device.name} {'açıldı' if state.is_on else 'kapatıldı'}."
        else:
            return f"Bilinmeyen komut: '{action}'. 'aç' veya 'kapat' kullanabilirsin."

    def parse_and_execute(self, command_line: str) -> Optional[str]:
        """
        LLM çıktısındaki 'KOMUT: <id_veya_isim> <eylem>' satırını işler.
        Komut bulunamazsa None döner.
        """
        if "KOMUT:" not in command_line:
            return None
        try:
            _, rest = command_line.split("KOMUT:", 1)
            parts = rest.strip().split(None, 1)
            if len(parts) < 2:
                return None
            device_ref, action = parts[0].strip(), parts[1].strip()
            return self.execute_command(device_ref, action)
        except Exception as e:
            logger.error(f"Komut ayrıştırma hatası: {e}")
            return None

    def _find_by_name(self, name: str) -> Optional[BaseDevice]:
        name_lower = name.lower()
        for d in self._devices.values():
            if name_lower in d.name.lower() or name_lower in d.id.lower():
                return d
        return None

    def cleanup(self):
        for d in self._devices.values():
            d.cleanup()
