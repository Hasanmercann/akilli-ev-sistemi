#!/bin/bash
# ============================================================
#  Akıllı Ev Sistemi — Raspberry Pi 5 Kurulum Scripti
#  Çalıştır: chmod +x install.sh && ./install.sh
# ============================================================
set -e

PYTHON=python3
VENV_DIR=".venv"
OLLAMA_MODEL="llama3.2:1b"

echo "========================================"
echo " Akıllı Ev Sistemi Kurulumu"
echo "========================================"

# ── Sistem paketleri ──────────────────────────────────────
echo ""
echo "[1/5] Sistem paketleri kuruluyor..."
sudo apt-get update -qq
sudo apt-get install -y \
    python3 python3-pip python3-venv \
    portaudio19-dev python3-pyaudio \
    espeak-ng \
    libopenblas-dev \
    ffmpeg \
    git curl

# ── Python sanal ortam ───────────────────────────────────
echo ""
echo "[2/5] Python sanal ortamı oluşturuluyor..."
$PYTHON -m venv $VENV_DIR
source $VENV_DIR/bin/activate
pip install --upgrade pip -q

# ── Python bağımlılıkları ─────────────────────────────────
echo ""
echo "[3/5] Python paketleri kuruluyor..."
pip install -r requirements.txt -q

# ── Ollama kurulumu ──────────────────────────────────────
echo ""
echo "[4/5] Ollama kuruluyor..."
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
else
    echo "Ollama zaten kurulu."
fi

echo "Ollama servis başlatılıyor..."
ollama serve &>/dev/null &
OLLAMA_PID=$!
sleep 3

echo "Model indiriliyor: $OLLAMA_MODEL (ilk indirme uzun sürebilir)..."
ollama pull $OLLAMA_MODEL

# ── Dizin yapısı ─────────────────────────────────────────
echo ""
echo "[5/5] Dizinler oluşturuluyor..."
mkdir -p logs models

# ── Systemd servisi (isteğe bağlı) ───────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_FILE="/etc/systemd/system/akilli-ev.service"

read -p "Sistem açılışında otomatik başlasın mı? [e/H] " auto_start
if [[ "$auto_start" =~ ^[Ee]$ ]]; then
    sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=Akıllı Ev Sistemi
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$SCRIPT_DIR
ExecStart=$SCRIPT_DIR/$VENV_DIR/bin/python $SCRIPT_DIR/main.py
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    sudo systemctl daemon-reload
    sudo systemctl enable akilli-ev.service
    echo "Servis kayıt edildi. 'sudo systemctl start akilli-ev' ile başlatabilirsin."
fi

echo ""
echo "========================================"
echo " Kurulum tamamlandı!"
echo "========================================"
echo ""
echo " Çalıştırmak için:"
echo "   source $VENV_DIR/bin/activate"
echo "   python main.py              # Sesli mod"
echo "   python main.py --mode text  # Metin modu (test)"
echo ""
echo " Model değiştirmek için:"
echo "   ollama pull phi3:mini"
echo "   # config/config.yaml → llm.ollama.model: 'phi3:mini'"
echo ""
