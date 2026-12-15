#!/usr/bin/env bash
# Extrae las secciones del ELF con "size -A" (Tabla 5).
# Uso: ./extraer_secciones.sh ruta/al/archivo.elf > secciones_listado2a.txt
# Arduino IDE 2: el .elf queda en la carpeta de compilación (Sketch > Exportar binario compilado
# genera build/). El size de Xtensa viene con el núcleo ESP32, por ejemplo:
#   ~/Library/Arduino15/packages/esp32/tools/esp-x32/*/bin/xtensa-esp32-elf-size  (macOS)
#   ~/.arduino15/packages/esp32/tools/esp-x32/*/bin/xtensa-esp32-elf-size         (Linux)
# En PlatformIO: ~/.platformio/packages/toolchain-xtensa-esp32/bin/xtensa-esp32-elf-size
SIZE=$(ls ~/Library/Arduino15/packages/esp32/tools/esp-x32/*/bin/xtensa-esp32-elf-size \
          ~/.arduino15/packages/esp32/tools/esp-x32/*/bin/xtensa-esp32-elf-size \
          ~/.platformio/packages/toolchain-xtensa-esp32/bin/xtensa-esp32-elf-size 2>/dev/null | head -1)
[ -z "$SIZE" ] && { echo "No se encontro xtensa-esp32-elf-size; ajusta la ruta." >&2; exit 1; }
"$SIZE" -A "$1" | grep -E "section|\.flash\.text|\.flash\.rodata|\.dram0\.data|\.dram0\.bss|Total"
