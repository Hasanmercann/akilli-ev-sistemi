import logging
import struct
from typing import Optional
from stt import BaseSTT
from tts import BaseTTS

logger = logging.getLogger(__name__)

WAKE_WORDS_DEFAULT = ["merhaba ev", "hey ev", "tamam ev"]


class AudioRecorder:
    """
    Mikrofon dinleyicisi.
    Wake word algılaması → ses kaydı → ham byte döner.
    """

    def __init__(self, audio_config: dict):
        self.sample_rate: int = audio_config.get("sample_rate", 16000)
        self.channels: int = audio_config.get("channels", 1)
        self.chunk_size: int = audio_config.get("chunk_size", 1024)
        self.silence_threshold: int = audio_config.get("silence_threshold", 500)
        self.silence_duration: float = audio_config.get("silence_duration", 1.5)
        self.max_duration: float = audio_config.get("max_recording_duration", 15)
        self._pa: Optional[pyaudio.PyAudio] = None
        self._stream = None

    def _open_stream(self):
        import pyaudio
        self._pa = pyaudio.PyAudio()
        self._stream = self._pa.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk_size,
        )

    def _close_stream(self):
        if self._stream:
            self._stream.stop_stream()
            self._stream.close()
        if self._pa:
            self._pa.terminate()

    def _amplitude(self, chunk: bytes) -> int:
        if not chunk:
            return 0
        data = struct.unpack(f"{len(chunk) // 2}h", chunk)
        return max(abs(s) for s in data)

    def record_until_silence(self) -> bytes:
        """Sessizlik algılanana kadar kaydeder, ham PCM bytes döner."""
        self._open_stream()
        frames = []
        silent_chunks = 0
        max_chunks = int(self.max_duration * self.sample_rate / self.chunk_size)
        silence_chunks_needed = int(self.silence_duration * self.sample_rate / self.chunk_size)

        logger.debug("Kayıt başladı...")
        try:
            for _ in range(max_chunks):
                chunk = self._stream.read(self.chunk_size, exception_on_overflow=False)
                frames.append(chunk)
                if self._amplitude(chunk) < self.silence_threshold:
                    silent_chunks += 1
                    if silent_chunks >= silence_chunks_needed and len(frames) > silence_chunks_needed:
                        break
                else:
                    silent_chunks = 0
        finally:
            self._close_stream()

        logger.debug(f"Kayıt bitti: {len(frames)} chunk")
        return b"".join(frames)

    def listen_for_wake_word(self, stt: BaseSTT, wake_words: list) -> bool:
        """
        Kısa bir ses parçası alır ve wake word içerip içermediğini kontrol eder.
        Push-to-talk modunda bu metot kullanılmaz.
        """
        self._open_stream()
        frames = []
        listen_chunks = int(3 * self.sample_rate / self.chunk_size)  # 3 saniyelik pencere
        try:
            for _ in range(listen_chunks):
                chunk = self._stream.read(self.chunk_size, exception_on_overflow=False)
                frames.append(chunk)
        finally:
            self._close_stream()

        audio_bytes = b"".join(frames)
        try:
            result = stt.transcribe(audio_bytes, self.sample_rate)
            text = result.text.lower().strip()
            logger.debug(f"Wake word kontrolü: '{text}'")
            return any(ww in text for ww in wake_words)
        except Exception as e:
            logger.debug(f"Wake word STT hatası: {e}")
            return False
