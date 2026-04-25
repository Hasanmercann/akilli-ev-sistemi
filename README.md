# Akıllı Ev Sistemi

Raspberry Pi 5 (8GB) üzerinde çalışan, sesli komutla kontrol edilen akıllı ev asistanı.

## Mimari

```
┌─────────────────────────────────────────────────────────┐
│                        main.py                          │
└────────────────────────┬────────────────────────────────┘
                         │
         ┌───────────────▼──────────────────┐
         │        core/assistant.py         │  ← Orkestratör
         └───────┬────────────┬─────────────┘
                 │            │
    ┌────────────▼──┐    ┌────▼────────────┐
    │   llm/        │    │   home/         │
    │  (swappable)  │    │  device_manager │
    └───────────────┘    └─────────────────┘

  Sesli pipeline:
  Mikrofon → STT → Assistant → LLM → TTS → Hoparlör
                                  ↓
                            Cihaz Kontrolü (GPIO/MQTT)
```

## Bileşenler ve Değiştirme

| Katman | Varsayılan | Alternatifler |
|--------|-----------|---------------|
| **STT** | faster-whisper (small) | vosk |
| **LLM** | Ollama llama3.2:1b | phi3:mini, gemma:2b, openai, gemini |
| **TTS** | espeak-ng | pyttsx3, gtts |
| **Cihaz** | GPIO | MQTT, Dummy |

### LLM Modelini Değiştirme

```bash
# 1. Yeni modeli indir
ollama pull phi3:mini

# 2. config/config.yaml içinde güncelle:
# llm:
#   ollama:
#     model: "phi3:mini"
```

### STT Sağlayıcısını Değiştirme
```yaml
# config/config.yaml
stt:
  provider: "vosk"   # "faster_whisper" → "vosk"
```

## Kurulum (Raspberry Pi 5)

```bash
git clone <repo>
cd "Akıllı Ev Sistemi"
chmod +x install.sh
./install.sh
```

## Çalıştırma

```bash
source .venv/bin/activate

# Sesli mod (wake word veya push-to-talk)
python main.py

# Metin modu (test için)
python main.py --mode text
```

## Yeni Cihaz Ekleme

`config/config.yaml` dosyasına ekle:
```yaml
devices:
  - id: "bahce_lambasi"
    name: "Bahçe Lambası"
    type: "light"
    interface: "gpio"    # gpio | mqtt | dummy
    gpio_pin: 25
```

## RPi5 Model Önerileri

| Model | RAM | Yanıt Süresi | Özellik |
|-------|-----|-------------|---------|
| `llama3.2:1b` | ~1GB | ~3-5s | Hızlı, Türkçe orta |
| `qwen2:1.5b` | ~1GB | ~3-5s | Türkçe iyi |
| `phi3:mini` | ~2GB | ~5-8s | Akıllı, dengeli |
| `gemma:2b` | ~2GB | ~6-10s | Kaliteli |
