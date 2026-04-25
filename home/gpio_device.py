import logging
from .base import BaseDevice, DeviceState

logger = logging.getLogger(__name__)


class GPIODevice(BaseDevice):
    """
    Raspberry Pi GPIO pini üzerinden kontrol edilen cihaz.
    RPi olmayan ortamda (geliştirme/test) otomatik olarak simüle eder.
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.pin: int = config["gpio_pin"]
        self._gpio = None
        self._simulated = False
        self._setup_gpio()

    def _setup_gpio(self):
        try:
            import RPi.GPIO as GPIO
            self._gpio = GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            GPIO.setup(self.pin, GPIO.OUT, initial=GPIO.LOW)
            logger.debug(f"GPIO pin {self.pin} hazır ({self.name})")
        except (ImportError, RuntimeError):
            logger.warning(
                f"RPi.GPIO mevcut değil — '{self.name}' (pin {self.pin}) simüle ediliyor."
            )
            self._simulated = True

    def turn_on(self) -> None:
        if self._simulated:
            logger.info(f"[SIM] {self.name} → AÇIK")
        else:
            self._gpio.output(self.pin, self._gpio.HIGH)
            logger.info(f"{self.name} → AÇIK (pin {self.pin})")
        self._state.is_on = True

    def turn_off(self) -> None:
        if self._simulated:
            logger.info(f"[SIM] {self.name} → KAPALI")
        else:
            self._gpio.output(self.pin, self._gpio.LOW)
            logger.info(f"{self.name} → KAPALI (pin {self.pin})")
        self._state.is_on = False

    def get_state(self) -> DeviceState:
        if not self._simulated and self._gpio:
            self._state.is_on = bool(self._gpio.input(self.pin))
        return self._state

    def cleanup(self) -> None:
        if not self._simulated and self._gpio:
            self._gpio.cleanup(self.pin)


class DummyDevice(BaseDevice):
    """
    Test ve geliştirme için sahte cihaz.
    interface: "dummy" olarak ayarlandığında kullanılır.
    """

    def turn_on(self) -> None:
        self._state.is_on = True
        logger.info(f"[DUMMY] {self.name} AÇIK")

    def turn_off(self) -> None:
        self._state.is_on = False
        logger.info(f"[DUMMY] {self.name} KAPALI")

    def get_state(self) -> DeviceState:
        return self._state
