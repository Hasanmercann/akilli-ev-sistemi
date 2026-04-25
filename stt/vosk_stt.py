import logging
import json
import os
from .base import BaseSTT, TranscriptionResult

logger = logging.getLogger(__name__)


class VoskSTT(BaseSTT):
    """
    Vosk kullanarak offline STT.
    Düşük RAM tüketimi gerekiyorsa tercih et.
    Model indir: https://alphacephei.com/vosk/models
    """

    def __init__(self, config: dict):
        self.config = config
        self._model = None
        self._load_model()

    def _load_model(self):
        try:
            from vosk import Model, KaldiRecognizer
            model_path = self.config.get("model_path", "models/vosk-model-tr")
            if not os.path.exists(model_path):
                raise FileNotFoundError(
                    f"Vosk model bulunamadı: {model_path}\n"
                    "İndir: https://alphacephei.com/vosk/models"
                )
            logger.info(f"Vosk modeli yükleniyor: {model_path}")
            self._model = Model(model_path)
            self._KaldiRecognizer = KaldiRecognizer
            logger.info("Vosk modeli hazır.")
        except ImportError:
            logger.error("vosk kurulu değil: pip install vosk")
            raise

    def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> TranscriptionResult:
        rec = self._KaldiRecognizer(self._model, sample_rate)
        rec.AcceptWaveform(audio_data)
        result = json.loads(rec.FinalResult())
        text = result.get("text", "").strip()
        logger.debug(f"Vosk transkripsiyon: '{text}'")
        return TranscriptionResult(text=text, language="tr")

    def transcribe_file(self, file_path: str) -> TranscriptionResult:
        import wave
        with wave.open(file_path, "rb") as wf:
            sample_rate = wf.getframerate()
            audio_data = wf.readframes(wf.getnframes())
        return self.transcribe(audio_data, sample_rate)

    def is_ready(self) -> bool:
        return self._model is not None
