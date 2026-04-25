import logging
import requests
from typing import List
from .base import BaseLLM, Message, LLMResponse

logger = logging.getLogger(__name__)


class OllamaLLM(BaseLLM):
    """
    Ollama ile yerel LLM.
    RPi5'de çalışan modeller: llama3.2:1b, phi3:mini, gemma:2b, qwen2:1.5b
    Model değiştirmek için config.yaml → llm.ollama.model alanını güncelle.
    """

    def __init__(self, config: dict):
        self.config = config
        self.base_url = config.get("base_url", "http://localhost:11434")
        self.model = config.get("model", "llama3.2:1b")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 256)
        self.timeout = config.get("timeout", 120)
        self.num_thread = config.get("num_thread", 0)  # 0 = otomatik

    def chat(self, messages: List[Message]) -> LLMResponse:
        options = {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            }
        if self.num_thread and self.num_thread > 0:
                options["num_thread"] = self.num_thread

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "options": options,
        }
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            text = data["message"]["content"].strip()
            tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
            logger.debug(f"Ollama yanıtı ({self.model}): {text[:80]}...")
            return LLMResponse(text=text, model=self.model, tokens_used=tokens)
        except requests.exceptions.ConnectionError:
            raise ConnectionError(
                f"Ollama'ya bağlanılamadı ({self.base_url}). "
                "'ollama serve' komutunu çalıştırdığından emin ol."
            )
        except requests.exceptions.Timeout:
            raise TimeoutError(f"Ollama yanıt vermedi ({self.timeout}s). Model: {self.model}")

    def get_model_name(self) -> str:
        return self.model

    def is_ready(self) -> bool:
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def list_available_models(self) -> List[str]:
        """Ollama'da kurulu modelleri listeler."""
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=5)
            r.raise_for_status()
            return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            return []
