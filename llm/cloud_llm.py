import logging
import os
from typing import List
from .base import BaseLLM, Message, LLMResponse

logger = logging.getLogger(__name__)


class OpenAILLM(BaseLLM):
    """OpenAI API ile LLM (internet bağlantısı gerektirir)."""

    def __init__(self, config: dict):
        self.config = config
        self.model = config.get("model", "gpt-4o-mini")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 512)
        api_key = config.get("api_key") or os.environ.get("OPENAI_API_KEY", "")
        if not api_key:
            raise ValueError("OpenAI API anahtarı eksik. config.yaml veya OPENAI_API_KEY env variable kullan.")
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("openai kurulu değil: pip install openai")

    def chat(self, messages: List[Message]) -> LLMResponse:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        text = response.choices[0].message.content.strip()
        tokens = response.usage.total_tokens if response.usage else 0
        return LLMResponse(text=text, model=self.model, tokens_used=tokens)

    def get_model_name(self) -> str:
        return self.model


class GeminiLLM(BaseLLM):
    """Google Gemini API ile LLM (internet bağlantısı gerektirir)."""

    def __init__(self, config: dict):
        self.config = config
        self.model = config.get("model", "gemini-1.5-flash")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 512)
        api_key = config.get("api_key") or os.environ.get("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("Gemini API anahtarı eksik. config.yaml veya GEMINI_API_KEY env variable kullan.")
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self._genai = genai
            self._model_obj = genai.GenerativeModel(self.model)
        except ImportError:
            raise ImportError("google-generativeai kurulu değil: pip install google-generativeai")

    def chat(self, messages: List[Message]) -> LLMResponse:
        # Gemini için mesajları dönüştür (system mesajı user'a eklenir)
        history = []
        system_text = ""
        for m in messages:
            if m.role == "system":
                system_text = m.content
            elif m.role == "user":
                content = f"{system_text}\n\n{m.content}" if system_text else m.content
                history.append({"role": "user", "parts": [content]})
                system_text = ""
            elif m.role == "assistant":
                history.append({"role": "model", "parts": [m.content]})

        last_user = history.pop() if history and history[-1]["role"] == "user" else None
        chat_session = self._model_obj.start_chat(history=history)
        if last_user:
            response = chat_session.send_message(last_user["parts"][0])
        else:
            response = chat_session.send_message("")

        return LLMResponse(text=response.text.strip(), model=self.model)

    def get_model_name(self) -> str:
        return self.model
