from abc import ABC, abstractmethod


class BaseTTS(ABC):
    """Tüm TTS sağlayıcılarının uygulaması gereken arayüz."""

    @abstractmethod
    def speak(self, text: str) -> None:
        """Metni sesli olarak okur (blocking)."""
        ...

    @abstractmethod
    def save(self, text: str, output_path: str) -> None:
        """Metni ses dosyasına kaydeder."""
        ...

    def is_ready(self) -> bool:
        return True
