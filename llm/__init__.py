from .base import BaseLLM, Message, LLMResponse
from .ollama_llm import OllamaLLM
from .cloud_llm import OpenAILLM, GeminiLLM


def create_llm(config: dict) -> BaseLLM:
    """
    Config'e göre doğru LLM sağlayıcısını oluşturur.
    Modeli değiştirmek için config.yaml → llm.provider ve ilgili model alanını güncelle.
    """
    provider = config.get("provider", "ollama")
    provider_config = config.get(provider, {})

    providers = {
        "ollama": OllamaLLM,
        "openai": OpenAILLM,
        "gemini": GeminiLLM,
    }

    if provider not in providers:
        raise ValueError(
            f"Bilinmeyen LLM sağlayıcı: '{provider}'. "
            f"Geçerli seçenekler: {list(providers.keys())}"
        )

    return providers[provider](provider_config)


__all__ = ["BaseLLM", "Message", "LLMResponse", "create_llm"]
