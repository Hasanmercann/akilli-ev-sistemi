import logging
import subprocess
import tempfile
import asyncio
import os
from .base import BaseTTS

logger = logging.getLogger(__name__)


class ESpeakTTS(BaseTTS):
    """
    eSpeak-NG ile offline TTS.
    RPi5 için en hafif seçenek. Türkçe desteği var.
    Kurulum: sudo apt install espeak-ng
    """

    def __init__(self, config: dict):
        self.config = config
        self.voice = config.get("voice", "tr")
        self.speed = config.get("speed", 150)
        self.pitch = config.get("pitch", 50)

    def speak(self, text: str) -> None:
        cmd = [
            "espeak-ng",
            "-v", self.voice,
            "-s", str(self.speed),
            "-p", str(self.pitch),
            text,
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except FileNotFoundError:
            raise RuntimeError("espeak-ng bulunamadı. Kur: sudo apt install espeak-ng")
        except subprocess.CalledProcessError as e:
            logger.error(f"eSpeak hatası: {e.stderr.decode()}")
            raise

    def save(self, text: str, output_path: str) -> None:
        cmd = [
            "espeak-ng",
            "-v", self.voice,
            "-s", str(self.speed),
            "-p", str(self.pitch),
            "-w", output_path,
            text,
        ]
        subprocess.run(cmd, check=True, capture_output=True)


class Pyttsx3TTS(BaseTTS):
    """
    pyttsx3 ile offline TTS.
    Windows/Linux/macOS destekler.
    """

    def __init__(self, config: dict):
        self.config = config
        try:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", config.get("rate", 150))
            self._engine.setProperty("volume", config.get("volume", 0.9))
            voice_lang = config.get("voice_lang", "tr")
            self._set_voice(voice_lang)
        except ImportError:
            raise ImportError("pyttsx3 kurulu değil: pip install pyttsx3")

    def _set_voice(self, lang: str):
        voices = self._engine.getProperty("voices")
        for v in voices:
            if lang.lower() in v.id.lower() or lang.lower() in (v.name or "").lower():
                self._engine.setProperty("voice", v.id)
                return
        logger.warning(f"'{lang}' ses bulunamadı, varsayılan kullanılıyor.")

    def speak(self, text: str) -> None:
        self._engine.say(text)
        self._engine.runAndWait()

    def save(self, text: str, output_path: str) -> None:
        self._engine.save_to_file(text, output_path)
        self._engine.runAndWait()


class GTTSTS(BaseTTS):
    """
    Google Text-to-Speech (çevrimiçi).
    İnternet bağlantısı gerektirir ama en doğal ses kalitesi.
    """

    def __init__(self, config: dict):
        self.config = config
        self.lang = config.get("lang", "tr")
        self.slow = config.get("slow", False)
        try:
            from gtts import gTTS
            import pygame
            self._gTTS = gTTS
            pygame.mixer.init()
            self._pygame = pygame
        except ImportError:
            raise ImportError("gtts/pygame kurulu değil: pip install gtts pygame")

    def speak(self, text: str) -> None:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp_path = f.name
        try:
            tts = self._gTTS(text=text, lang=self.lang, slow=self.slow)
            tts.save(tmp_path)
            self._pygame.mixer.music.load(tmp_path)
            self._pygame.mixer.music.play()
            while self._pygame.mixer.music.get_busy():
                self._pygame.time.Clock().tick(10)
        finally:
            os.unlink(tmp_path)

    def save(self, text: str, output_path: str) -> None:
        tts = self._gTTS(text=text, lang=self.lang, slow=self.slow)
        tts.save(output_path)


class EdgeTTS(BaseTTS):
    """
    Microsoft Edge Neural TTS — ücretsiz, doğal Türkçe ses.
    İnternet bağlantısı gerektirir.
    Türkçe sesler: tr-TR-EmelNeural (kadın), tr-TR-AhmetNeural (erkek)
    Kurulum: pip install edge-tts
    """

    def __init__(self, config: dict):
        self.voice = config.get("voice", "tr-TR-EmelNeural")
        self.rate = config.get("rate", "+0%")    # "+10%" hızlı, "-10%" yavaş
        self.volume = config.get("volume", "+0%")
        try:
            import edge_tts
            self._edge_tts = edge_tts
        except ImportError:
            raise ImportError("edge-tts kurulu değil: pip install edge-tts")

    def _run(self, coro):
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                raise RuntimeError
            return loop.run_until_complete(coro)
        except RuntimeError:
            return asyncio.run(coro)

    def speak(self, text: str) -> None:
        try:
            import pygame
        except ImportError:
            raise ImportError("pygame kurulu değil: pip install pygame")

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp_path = f.name
        try:
            self._run(self._save_async(text, tmp_path))
            pygame.mixer.init()
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.quit()
        finally:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

    async def _save_async(self, text: str, path: str):
        communicate = self._edge_tts.Communicate(text, self.voice, rate=self.rate, volume=self.volume)
        await communicate.save(path)

    def save(self, text: str, output_path: str) -> None:
        self._run(self._save_async(text, output_path))
