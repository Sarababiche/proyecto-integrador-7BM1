/*
  Práctica 1 - Listado 4: costo de la MAC en float32 e int8
  Producto punto de longitud N repetido REPS veces a 240, 160 y 80 MHz (N=1024)
  y a 240 MHz con N=256 y N=4096. Para ESP32-C3 el máximo es 160 MHz.
  Copia la salida a datos/listado4_mac.txt y usa datos/parsear_benchmark.py.
*/
#include <Arduino.h>
#include <esp_timer.h>
#include <stdint.h>

const int MAX_N = 4096, REPS = 1000;
float wf[MAX_N], xf[MAX_N];
int8_t wq[MAX_N], xq[MAX_N];
volatile float sumideroF = 0;
volatile int32_t sumideroQ = 0;

__attribute__((noinline)) float macFloat(int n) {
  float a = 0;
  for (int i = 0; i < n; i++) a += wf[i] * xf[i];
  return a;
}
__attribute__((noinline)) int32_t macInt8(int n) {
  int32_t a = 0;
  for (int i = 0; i < n; i++) a += (int32_t)wq[i] * (int32_t)xq[i];
  return a;
}

void medir(uint32_t mhz, int n) {
  if (!setCpuFrequencyMhz(mhz)) {
    Serial.printf("%lu MHz no soportados\n", (unsigned long)mhz);
    return;
  }
  delay(30);
  uint32_t c0 = ESP.getCycleCount();
  int64_t t0 = esp_timer_get_time();
  for (int r = 0; r < REPS; r++) { sumideroF = macFloat(n); asm volatile("" ::: "memory"); }
  int64_t tf = esp_timer_get_time() - t0;
  uint32_t cf = ESP.getCycleCount() - c0;

  c0 = ESP.getCycleCount();
  t0 = esp_timer_get_time();
  for (int r = 0; r < REPS; r++) { sumideroQ = macInt8(n); asm volatile("" ::: "memory"); }
  int64_t tq = esp_timer_get_time() - t0;
  uint32_t cq = ESP.getCycleCount() - c0;

  float total = (float)n * REPS;
  Serial.printf("%3u MHz N=%4d | float32 %8.2f ns/MAC %7.2f ciclos/MAC | int8 %8.2f ns/MAC %7.2f ciclos/MAC\n",
                (unsigned)getCpuFrequencyMhz(), n,
                tf * 1000.0f / total, cf / total, tq * 1000.0f / total, cq / total);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\n=== PRACTICA 1 / LISTADO 4: BENCHMARK MAC ===");
  randomSeed((uint32_t)esp_timer_get_time());
  for (int i = 0; i < MAX_N; i++) {
    wf[i] = (float)random(-1000, 1000) / 1000.0f;
    xf[i] = (float)random(-1000, 1000) / 1000.0f;
    wq[i] = (int8_t)random(-128, 128);
    xq[i] = (int8_t)random(-128, 128);
  }
  Serial.println("Configuracion | float32 e int8: ns/MAC y ciclos/MAC");
  medir(240, 1024); medir(160, 1024); medir(80, 1024);
  medir(240, 256);  medir(240, 4096);
  setCpuFrequencyMhz(240);
  Serial.printf("Sumideros: %f / %ld\n", (double)sumideroF, (long)sumideroQ);
  Serial.println("Fin.");
}

void loop() {}
