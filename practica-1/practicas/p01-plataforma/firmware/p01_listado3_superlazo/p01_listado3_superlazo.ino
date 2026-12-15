/*
  Práctica 1 - Listado 3: superlazo no bloqueante con millis()
  LED a 2 Hz (cambia de estado cada 250 ms; periodo completo 500 ms) y reporte a 1 Hz.
  MODO: 1 = superlazo base | 2 = con delay(1) | 3 = Serial.printf en cada iteración
  Cambia MODO y vuelve a cargar para cada condición de la Tabla 6.
  Mide el periodo del LED con osciloscopio/analizador lógico o con el video.
*/
#include <Arduino.h>

#define MODO 1
#define IMPRIMIR_CAMBIOS 0  // 1 = imprime cada cambio del LED para medir el periodo (datos/periodo_led.py)
#define LED_PIN 2
#define T_LED_MS 250UL
#define T_REPORTE_MS 1000UL

uint32_t tLed = 0, tReporte = 0, iteraciones = 0;
bool ledEncendido = false;

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Serial.printf("\n=== PRACTICA 1 / LISTADO 3: SUPERLAZO | MODO=%d ===\n", MODO);
  tLed = tReporte = millis();
}

void loop() {
  uint32_t ahora = millis();
  ++iteraciones;

  // La resta sin signo tolera el desbordamiento de millis().
  if ((uint32_t)(ahora - tLed) >= T_LED_MS) {
    tLed += T_LED_MS;  // suma el periodo (no "ahora") para no acumular deriva
    ledEncendido = !ledEncendido;
    digitalWrite(LED_PIN, ledEncendido ? HIGH : LOW);
#if IMPRIMIR_CAMBIOS
    Serial.printf("LED=%d t=%lu\n", (int)ledEncendido, (unsigned long)ahora);
#endif
  }
#if MODO == 3
  Serial.printf("iteracion=%lu t=%lu ms\n", (unsigned long)iteraciones, (unsigned long)ahora);
#endif
  if ((uint32_t)(ahora - tReporte) >= T_REPORTE_MS) {
    tReporte += T_REPORTE_MS;
    Serial.printf("t=%lu ms | iteraciones/seg=%lu | heap_libre=%u bytes\n",
                  (unsigned long)ahora, (unsigned long)iteraciones, (unsigned)ESP.getFreeHeap());
    iteraciones = 0;
  }
#if MODO == 2
  delay(1);
#endif
}
