from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from enum import Enum


class DeviceType(str, Enum):
    LIGHT = "light"
    SWITCH = "switch"
    LOCK = "lock"
    THERMOSTAT = "thermostat"
    SENSOR = "sensor"


@dataclass
class DeviceState:
    device_id: str
    is_on: bool = False
    value: Optional[Any] = None       # Dimmer seviyesi, sıcaklık vs.
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_description(self) -> str:
        status = "açık" if self.is_on else "kapalı"
        if self.value is not None:
            return f"{status} (değer: {self.value})"
        return status


class BaseDevice(ABC):
    """Tüm ev cihazlarının uygulaması gereken arayüz."""

    def __init__(self, config: dict):
        self.id: str = config["id"]
        self.name: str = config["name"]
        self.device_type: DeviceType = DeviceType(config.get("type", "switch"))
        self._state = DeviceState(device_id=self.id)

    @abstractmethod
    def turn_on(self) -> None:
        ...

    @abstractmethod
    def turn_off(self) -> None:
        ...

    @abstractmethod
    def get_state(self) -> DeviceState:
        ...

    def toggle(self) -> None:
        state = self.get_state()
        if state.is_on:
            self.turn_off()
        else:
            self.turn_on()

    def cleanup(self) -> None:
        """Uygulama kapanırken kaynakları temizle."""
        pass
