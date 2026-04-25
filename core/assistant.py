import logging
import re
from collections import deque
from typing import List, Optional

from llm.base import BaseLLM, Message, LLMResponse
from home.device_manager import DeviceManager

logger = logging.getLogger(__name__)

COMMAND_PATTERN = re.compile(r"KOMUT:\s*(\S+)\s+(.+)", re.IGNORECASE)


class Assistant:
    """
    Merkezi asistan orkestratörü.
    STT → LLM → TTS → Cihaz Kontrolü akışını yönetir.
    """

    def __init__(
        self,
        llm: BaseLLM,
        device_manager: DeviceManager,
        assistant_config: dict,
        llm_config: dict,
    ):
        self._llm = llm
        self._devices = device_manager
        self._name = assistant_config.get("name", "Ev Asistanı")
        self._system_prompt_template = llm_config.get("system_prompt", "")
        self._history: deque = deque(maxlen=10)   # Son 10 mesaj geçmiş

    def _build_system_prompt(self) -> str:
        return self._system_prompt_template.format(
            assistant_name=self._name,
            devices=self._devices.device_list_description(),
            device_states=self._devices.states_description(),
        )

    def _build_messages(self, user_text: str) -> List[Message]:
        messages = [Message(role="system", content=self._build_system_prompt())]
        messages.extend(self._history)
        messages.append(Message(role="user", content=user_text))
        return messages

    def process(self, user_text: str) -> str:
        """
        Kullanıcı metnini alır, LLM'e gönderir, cihaz komutlarını çalıştırır
        ve TTS için yanıt metnini döner.
        """
        logger.info(f"Kullanıcı: {user_text}")
        messages = self._build_messages(user_text)

        try:
            response: LLMResponse = self._llm.chat(messages)
        except (ConnectionError, TimeoutError) as e:
            logger.error(f"LLM hatası: {e}")
            return "Üzgünüm, dil modeline bağlanamıyorum şu an."

        raw_text = response.text
        logger.info(f"LLM yanıtı: {raw_text}")

        # Cihaz komutlarını ayıkla ve çalıştır
        reply_lines = []
        command_results = []
        for line in raw_text.splitlines():
            match = COMMAND_PATTERN.search(line)
            if match:
                device_ref, action = match.group(1), match.group(2)
                result = self._devices.execute_command(device_ref, action)
                if result:
                    command_results.append(result)
                    logger.info(f"Komut sonucu: {result}")
            else:
                reply_lines.append(line)

        # Cihaz komutları varsa yanıta ekle
        clean_reply = "\n".join(l for l in reply_lines if l.strip()).strip()
        if command_results and not clean_reply:
            clean_reply = " ".join(command_results)
        elif command_results:
            clean_reply = clean_reply + " " + " ".join(command_results)

        if not clean_reply:
            clean_reply = "Anladım."

        # Geçmişe ekle
        self._history.append(Message(role="user", content=user_text))
        self._history.append(Message(role="assistant", content=clean_reply))

        return clean_reply

    def reset_history(self):
        """Konuşma geçmişini temizle."""
        self._history.clear()
        logger.info("Konuşma geçmişi temizlendi.")
