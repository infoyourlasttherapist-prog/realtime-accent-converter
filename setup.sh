#!/usr/bin/env bash
# setup.sh – One-shot macOS setup for the Accent Converter
# Run once: bash setup.sh

set -euo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== Accent Converter – macOS Setup ===${NC}\n"

# 1. Homebrew
if ! command -v brew &>/dev/null; then
  echo -e "${YELLOW}Installing Homebrew…${NC}"
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

# 2. BlackHole virtual audio device
if ! system_profiler SPAudioDataType 2>/dev/null | grep -qi "blackhole"; then
  echo -e "${YELLOW}Installing BlackHole 2ch (virtual microphone)…${NC}"
  brew install blackhole-2ch
  echo -e "${GREEN}BlackHole installed.${NC}"
  echo "  → After setup, go to System Settings → Sound → Output and make sure"
  echo "    BlackHole 2ch appears in the device list."
else
  echo -e "${GREEN}BlackHole already installed.${NC}"
fi

# 3. Python virtual environment
if [ ! -d ".venv" ]; then
  echo -e "${YELLOW}Creating Python virtual environment (.venv)…${NC}"
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

echo -e "${YELLOW}Installing Python dependencies…${NC}"
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo -e "${GREEN}Python dependencies installed.${NC}"

# 4. .env file
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo -e "\n${YELLOW}Created .env from template.${NC}"
  echo "  → Open .env and set your GROQ_API_KEY (https://console.groq.com)"
else
  echo -e "${GREEN}.env already exists.${NC}"
fi

echo -e "\n${GREEN}Setup complete!${NC}"
echo ""
echo "Next steps:"
echo "  1.  Edit .env → add GROQ_API_KEY"
echo "  2.  source .venv/bin/activate"
echo "  3.  python main.py --list-devices   (confirm BlackHole appears)"
echo "  4.  python main.py --test-tts       (hear a sample American-accent sentence)"
echo "  5.  In Teams/Meet → Settings → Microphone → select 'BlackHole 2ch'"
echo "  6.  python main.py                  (start live accent conversion)"
