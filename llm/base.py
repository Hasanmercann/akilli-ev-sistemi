from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Message:
    role: str   # "user" | "assistant" | "system"
    content: str


@dataclass
class LLMResponse:
    text: str
    model: str = ""
    tokens_used: int = 0


class BaseLLM(ABC):
    """Tüm LLM sağlayıcılarının uygulaması gereken arayüz."""

    @abstractmethod
    def chat(self, messages: List[Message]) -> LLMResponse:
        """Mesaj geçmişi ile yanıt üretir."""
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        """Kullanılan model adını döner."""
        ...

    def is_ready(self) -> bool:
        return True
