from .base import BaseSTT, TranscriptionResult
from .faster_whisper_stt import FasterWhisperSTT
from .vosk_stt import VoskSTT


def create_stt(config: dict) -> BaseSTT:
    """
    Config'e göre doğru STT sağlayıcısını oluşturur.
    config.yaml içindeki stt.provider değerini kullanır.
    """
    provider = config.get("provider", "faster_whisper")
    provider_config = config.get(provider, {})

    providers = {
        "faster_whisper": FasterWhisperSTT,
        "vosk": VoskSTT,
    }

    if provider not in providers:
        raise ValueError(
            f"Bilinmeyen STT sağlayıcı: '{provider}'. "
            f"Geçerli seçenekler: {list(providers.keys())}"
        )

    return providers[provider](provider_config)


__all__ = ["BaseSTT", "TranscriptionResult", "create_stt"]
