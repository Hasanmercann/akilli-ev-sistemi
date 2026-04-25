from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class TranscriptionResult:
    text: str
    confidence: float = 1.0
    language: str = "tr"


class BaseSTT(ABC):
    """Tüm STT sağlayıcılarının uygulaması gereken arayüz."""

    @abstractmethod
    def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> TranscriptionResult:
        """Ham ses verisini metne çevirir."""
        ...

    @abstractmethod
    def transcribe_file(self, file_path: str) -> TranscriptionResult:
        """Ses dosyasını metne çevirir."""
        ...

    def is_ready(self) -> bool:
        """Modelin hazır olup olmadığını döner."""
        return True
