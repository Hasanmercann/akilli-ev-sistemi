import logging
import io
import numpy as np
from .base import BaseSTT, TranscriptionResult

logger = logging.getLogger(__name__)


class FasterWhisperSTT(BaseSTT):
    """
    faster-whisper kullanarak STT.
    RPi5'de int8 quantization ile iyi performans verir.
    """

    def __init__(self, config: dict):
        self.config = config
        self._model = None
        self._load_model()

    def _load_model(self):
        try:
            from faster_whisper import WhisperModel
            model_size = self.config.get("model_size", "small")
            device = self.config.get("device", "cpu")
            compute_type = self.config.get("compute_type", "int8")
            logger.info(f"Whisper modeli yükleniyor: {model_size} ({device}/{compute_type})")
            self._model = WhisperModel(model_size, device=device, compute_type=compute_type)
            logger.info("Whisper modeli hazır.")
        except ImportError:
            logger.error("faster-whisper kurulu değil: pip install faster-whisper")
            raise

    def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> TranscriptionResult:
        if self._model is None:
            raise RuntimeError("Whisper modeli yüklenmedi.")

        audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        language = self.config.get("language", "tr")

        segments, info = self._model.transcribe(
            audio_array,
            language=language if language != "auto" else None,
            beam_size=5,
            vad_filter=True,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        logger.debug(f"Transkripsiyon: '{text}' (dil: {info.language})")
        return TranscriptionResult(text=text, language=info.language)

    def transcribe_file(self, file_path: str) -> TranscriptionResult:
        language = self.config.get("language", "tr")
        segments, info = self._model.transcribe(
            file_path,
            language=language if language != "auto" else None,
            beam_size=5,
            vad_filter=True,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return TranscriptionResult(text=text, language=info.language)

    def is_ready(self) -> bool:
        return self._model is not None
