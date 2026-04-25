#!/usr/bin/env python3
"""
Akıllı Ev Sistemi — Ana Giriş Noktası
======================================
Çalıştırmak için:
    python main.py                    # Sesli mod
    python main.py --mode text        # Metin modu (test)
    python main.py --config config/config.yaml
"""

import argparse
import logging
import os
import sys
import time

import yaml


def setup_logging(log_config: dict):
    level = getattr(logging, log_config.get("level", "INFO").upper(), logging.INFO)
    log_file = log_config.get("file", "logs/assistant.log")
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    handlers = [
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_file, encoding="utf-8"),
    ]
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_voice_mode(assistant, recorder, stt, tts, wake_words: list, use_wake_word: bool):
    """Sürekli dinleme döngüsü — sesli mod."""
    logger = logging.getLogger(__name__)

    if use_wake_word:
        print(f"\nDinliyorum... '{wake_words[0]}' diyerek başlat. Çıkmak için Ctrl+C\n")
    else:
        print("\nPush-to-talk modu: Enter'a bas, konuş, sessiz kal.\nÇıkmak için Ctrl+C\n")

    while True:
        try:
            if use_wake_word:
                # Wake word için sürekli kısa pencereler dinle
                detected = recorder.listen_for_wake_word(stt, wake_words)
                if not detected:
                    continue
                tts.speak("Evet?")

            else:
                # Push-to-talk
                input("[ Enter'a bas ve konuş... ]")

            print("Dinliyorum...", end=" ", flush=True)
            audio_bytes = recorder.record_until_silence()
            print("İşleniyor...")

            result = stt.transcribe(audio_bytes)
            user_text = result.text.strip()

            if not user_text:
                logger.debug("Boş transkripsiyon, atlanıyor.")
                continue

            print(f"Sen: {user_text}")

            if user_text.lower() in {"çıkış", "kapat", "güle güle", "hoşça kal"}:
                tts.speak("Görüşürüz!")
                break

            reply = assistant.process(user_text)
            print(f"Asistan: {reply}")
            tts.speak(reply)

        except KeyboardInterrupt:
            print("\nÇıkılıyor...")
            break
        except Exception as e:
            logger.error(f"Döngü hatası: {e}", exc_info=True)
            time.sleep(1)


def run_text_mode(assistant):
    """Klavye ile test modu."""
    print("\nMetin modu — çıkmak için 'çıkış' yaz.\n")
    while True:
        try:
            user_text = input("Sen: ").strip()
            if not user_text:
                continue
            if user_text.lower() in {"çıkış", "exit", "quit"}:
                print("Görüşürüz!")
                break
            reply = assistant.process(user_text)
            print(f"Asistan: {reply}\n")
        except KeyboardInterrupt:
            print("\nÇıkılıyor...")
            break


def main():
    parser = argparse.ArgumentParser(description="Akıllı Ev Asistanı")
    parser.add_argument("--config", default="config/config.yaml", help="Config dosya yolu")
    parser.add_argument(
        "--mode",
        choices=["voice", "text"],
        default=None,
        help="Çalışma modu (varsayılan config'den okunur)",
    )
    args = parser.parse_args()

    # Config yükle
    cfg = load_config(args.config)
    setup_logging(cfg.get("logging", {}))
    logger = logging.getLogger(__name__)
    logger.info("Akıllı Ev Sistemi başlatılıyor...")

    # Mod belirle
    input_mode = args.mode or cfg.get("A", {}).get("input_mode", "voice")

    # Bileşenleri oluştur
    from stt import create_stt
    from llm import create_llm
    from tts import create_tts
    from home import DeviceManager
    from core import Assistant, AudioRecorder

    logger.info("STT yükleniyor...")
    stt = create_stt(cfg["stt"]) if input_mode == "voice" else None

    logger.info("LLM yükleniyor...")
    llm = create_llm(cfg["llm"])
    if not llm.is_ready():
        logger.error("LLM hazır değil! Ollama çalışıyor mu? 'ollama serve' dene.")
        sys.exit(1)

    logger.info("TTS yükleniyor...")
    tts = create_tts(cfg["tts"]) if input_mode == "voice" else None

    logger.info("Cihazlar yükleniyor...")
    devices = DeviceManager(cfg.get("devices", []))

    assistant = Assistant(
        llm=llm,
        device_manager=devices,
        assistant_config=cfg.get("A", {}),
        llm_config=cfg.get("llm", {}),
    )

    logger.info(
        f"Hazır | Mod: {input_mode} | LLM: {llm.get_model_name()} | "
        f"Cihazlar: {len(cfg.get('devices', []))}"
    )

    try:
        if input_mode == "text":
            run_text_mode(assistant)
        else:
            recorder = AudioRecorder(cfg.get("audio", {}))
            wake_word_raw = cfg.get("A", {}).get("wake_word", "")
            wake_words = [w.strip() for w in wake_word_raw.split(",") if w.strip()]
            use_wake_word = bool(wake_words)
            run_voice_mode(assistant, recorder, stt, tts, wake_words, use_wake_word)
    finally:
        devices.cleanup()
        logger.info("Sistem kapatıldı.")


if __name__ == "__main__":
    main()
