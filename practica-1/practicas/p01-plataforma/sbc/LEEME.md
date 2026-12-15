# sbc/

1. `./preparar_sbc.sh` crea el venv e instala NumPy (guarda la captura de SSH como evidencia).
2. `python bench_mac.py | tee salida_sbc.txt` (dentro del venv, en la SBC).
3. Sube `salida_sbc.txt` y llena la Tabla 8 del README.
