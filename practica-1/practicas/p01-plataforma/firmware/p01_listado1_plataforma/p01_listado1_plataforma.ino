/*
  Práctica 1 - Listado 1: datos de la plataforma (hardware y memoria)
  ESP32 DevKit V1 | Monitor Serie a 115200 baudios.
  Copia la salida completa a datos/listado1_plataforma.txt
*/
#include <Arduino.h>
#include <WiFi.h>
#include <esp_ota_ops.h>

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println();
  Serial.println("=== PRACTICA 1 / LISTADO 1: PLATAFORMA ===");
  Serial.printf("Chip: %s | revision: %u | nucleos: %u\n",
                ESP.getChipModel(), (unsigned)ESP.getChipRevision(), (unsigned)ESP.getChipCores());
  Serial.printf("CPU: %u MHz | Flash: %u bytes\n",
                (unsigned)getCpuFrequencyMhz(), (unsigned)ESP.getFlashChipSize());
  Serial.printf("Sketch: %u bytes | libre para sketch: %u bytes\n",
                (unsigned)ESP.getSketchSize(), (unsigned)ESP.getFreeSketchSpace());
  Serial.printf("Heap total: %u | libre: %u | minimo libre: %u | bloque maximo: %u bytes\n",
                (unsigned)ESP.getHeapSize(), (unsigned)ESP.getFreeHeap(),
                (unsigned)ESP.getMinFreeHeap(), (unsigned)ESP.getMaxAllocHeap());
  Serial.printf("PSRAM total: %u | libre: %u bytes\n",
                (unsigned)ESP.getPsramSize(), (unsigned)ESP.getFreePsram());
  Serial.printf("ESP-IDF/SDK: %s\n", ESP.getSdkVersion());
#ifdef ESP_ARDUINO_VERSION_MAJOR
  Serial.printf("Nucleo Arduino-ESP32: %d.%d.%d\n",
                ESP_ARDUINO_VERSION_MAJOR, ESP_ARDUINO_VERSION_MINOR, ESP_ARDUINO_VERSION_PATCH);
#endif
  const esp_partition_t *run = esp_ota_get_running_partition();
  const esp_partition_t *sig = esp_ota_get_next_update_partition(NULL);
  if (run) Serial.printf("Particion en ejecucion: %s | direccion 0x%x | tamano %u bytes\n",
                         run->label, (unsigned)run->address, (unsigned)run->size);
  if (sig) Serial.printf("Siguiente particion OTA: %s | direccion 0x%x | tamano %u bytes\n",
                         sig->label, (unsigned)sig->address, (unsigned)sig->size);
  WiFi.mode(WIFI_STA);
  Serial.printf("MAC Wi-Fi STA: %s\n", WiFi.macAddress().c_str());
}

void loop() {}
