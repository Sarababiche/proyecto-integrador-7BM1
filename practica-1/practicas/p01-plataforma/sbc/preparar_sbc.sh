#!/usr/bin/env bash
# Prepara el entorno en la SBC (Raspberry Pi OS Lite 64-bit). Guarda la salida como evidencia.
set -e
uname -a; cat /etc/os-release | head -3
sudo apt update && sudo apt install -y python3-venv
python3 -m venv ~/venv-p01
source ~/venv-p01/bin/activate
pip install -r requirements.txt
python -c "import numpy; print('NumPy', numpy.__version__)"
