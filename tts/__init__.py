import sys
import shutil
import logging

from .base import BaseTTS
from .providers import ESpeakTTS, Pyttsx3TTS, GTTSTS, EdgeTTS

logger = logging.getLogger(__name__)


def create_tts(config: dict) -> BaseTTS:
    provider = config.get("provider", "espeak")

    # "espeak" seçiliyken Windows'ta binary yoksa edge-tts'e geç (Türkçe için)
    if provider == "espeak" and sys.platform == "win32":
        if shutil.which("espeak-ng") is None and shutil.which("espeak") is None:
            logger.warning(
                "espeak-ng Windows'ta bulunamadı — edge-tts'e geçiliyor (Türkçe için). "
                "RPi5'te 'sudo apt install espeak-ng' ile kurulabilir."
            )
            provider = "edge"

    provider_config = config.get(provider, {})

    providers = {
        "espeak": ESpeakTTS,
        "pyttsx3": Pyttsx3TTS,
        "gtts": GTTSTS,
        "edge": EdgeTTS,
    }

    if provider not in providers:
        raise ValueError(
            f"Bilinmeyen TTS sağlayıcı: '{provider}'. "
            f"Geçerli seçenekler: {list(providers.keys())}"
        )

    return providers[provider](provider_config)


__all__ = ["BaseTTS", "create_tts"]
