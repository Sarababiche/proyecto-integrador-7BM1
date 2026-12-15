#include <Arduino.h>
#include <WiFi.h>
#include <esp_timer.h>
#include <stdint.h>

/*
 PRACTICA 1 - ESP32 integrado (Wokwi)
 Monitor Serie: 115200 baudios
 1 plataforma/memoria | 2 superlazo base | 3 delay(1)
 4 Serial por iteracion | 5 benchmark MAC | 6 aviso SBC

 MEMORY_TEST: 1=const (.flash.rodata esperado)
              2=global inicializado (.dram0.data esperado)
              3=global sin inicializar (.dram0.bss esperado)
 Cambia el valor y recompila para cada variante. Verifica ELF/MAP para
 confirmar secciones. Los tiempos de Wokwi no son mediciones fisicas.
*/
#define LED_PIN 2
#define T_LED_MS 250UL
#define T_REPORTE_MS 1000UL
#define MEMORY_TEST 1
#define IMPRIMIR_CAMBIOS 0   // 1 = imprime cada cambio del LED para medir el periodo (datos/periodo_led.py)

#if MEMORY_TEST == 1
const int8_t pesos[16384] = {1,2,3};
#elif MEMORY_TEST == 2
int8_t pesos[16384] = {1,2,3};
#elif MEMORY_TEST == 3
int8_t pesos[16384];
#else
#error "MEMORY_TEST debe ser 1, 2 o 3"
#endif

volatile int8_t lecturaPesos = 0;
uint32_t tLed=0, tReporte=0, iteraciones=0;
bool ledEncendido=false;
uint8_t modo=0; // 0 menu, 1 base, 2 delay, 3 serial por iteracion

const int MAX_N=4096, REPS=1000;
float wf[MAX_N], xf[MAX_N];
int8_t wq[MAX_N], xq[MAX_N];
volatile float sumideroF=0;
volatile int32_t sumideroQ=0;

void menu() {
  Serial.println();
  Serial.println(F("===== PRACTICA 1 / MENU ====="));
  Serial.println(F("1 - Parte A: plataforma y memoria"));
  Serial.println(F("2 - Parte B(a): superlazo sin delay()"));
  Serial.println(F("3 - Parte B(b): superlazo con delay(1)"));
  Serial.println(F("4 - Parte B(c): Serial.printf por iteracion"));
  Serial.println(F("5 - Parte C: benchmark MAC float32/int8"));
  Serial.println(F("6 - Parte D: aviso SBC (requiere Raspberry Pi real)"));
  Serial.println(F("Envia una opcion 1-6 por Monitor Serie."));
}

void plataforma() {
  Serial.println(F("\n--- PARTE A: PLATAFORMA ---"));
  Serial.printf("Chip: %s | revision: %u | nucleos: %u\n",
    ESP.getChipModel(), (unsigned)ESP.getChipRevision(), (unsigned)ESP.getChipCores());
  Serial.printf("CPU: %u MHz | Flash: %u bytes\n",
    (unsigned)getCpuFrequencyMhz(), (unsigned)ESP.getFlashChipSize());
  Serial.printf("Sketch: %u bytes | libre sketch: %u bytes\n",
    (unsigned)ESP.getSketchSize(), (unsigned)ESP.getFreeSketchSpace());
  Serial.printf("Heap total: %u | libre: %u | minimo libre: %u | bloque maximo: %u bytes\n",
    (unsigned)ESP.getHeapSize(), (unsigned)ESP.getFreeHeap(),
    (unsigned)ESP.getMinFreeHeap(), (unsigned)ESP.getMaxAllocHeap());
  Serial.printf("PSRAM total: %u | libre: %u bytes\n",
    (unsigned)ESP.getPsramSize(), (unsigned)ESP.getFreePsram());
  Serial.printf("ESP-IDF/SDK: %s\n", ESP.getSdkVersion());
  WiFi.mode(WIFI_STA);
  Serial.printf("MAC Wi-Fi STA: %s\n", WiFi.macAddress().c_str());
  lecturaPesos=pesos[(uint32_t)micros()%16384U];
  Serial.printf("MEMORY_TEST=%d; lectura de pesos=%d\n", MEMORY_TEST, (int)lecturaPesos);
  if(MEMORY_TEST==1) Serial.println(F("const inicializado: ubicacion esperada .flash.rodata"));
  if(MEMORY_TEST==2) Serial.println(F("global inicializado no const: .dram0.data"));
  if(MEMORY_TEST==3) Serial.println(F("global sin inicializar: .dram0.bss"));
  Serial.println(F("Confirma las secciones con ELF/MAP/size; no se deducen del monitor serie."));
  Serial.println(F("Anota tambien almacenamiento de programa y memoria dinamica del IDE."));
}

void iniciarSuperlazo(uint8_t m) {
  modo=m; tLed=millis(); tReporte=millis(); iteraciones=0;
  ledEncendido=false; pinMode(LED_PIN,OUTPUT); digitalWrite(LED_PIN,LOW);
  Serial.println(F("Superlazo activo. Reinicia la simulacion para volver al menu."));
  Serial.println(F("Cambio cada 250 ms; periodo completo esperado 500 ms (2 Hz)."));
}

void superlazo() {
  uint32_t ahora=millis(); ++iteraciones;
  if((uint32_t)(ahora-tLed)>=T_LED_MS) {
    tLed+=T_LED_MS;
    ledEncendido=!ledEncendido;
    digitalWrite(LED_PIN,ledEncendido?HIGH:LOW);
#if IMPRIMIR_CAMBIOS
    Serial.printf("LED=%d t=%lu\n",(int)ledEncendido,(unsigned long)ahora);
#endif
  }
  if(modo==3) Serial.printf("iteracion=%lu t=%lu ms\n",(unsigned long)iteraciones,(unsigned long)ahora);
  if((uint32_t)(ahora-tReporte)>=T_REPORTE_MS) {
    tReporte+=T_REPORTE_MS;
    Serial.printf("t=%lu ms | iteraciones/seg=%lu | heap_libre=%u bytes\n",
      (unsigned long)ahora,(unsigned long)iteraciones,(unsigned)ESP.getFreeHeap());
    iteraciones=0;
  }
  if(modo==2) delay(1);
}

__attribute__((noinline)) float macFloat(int n) {
  float a=0; for(int i=0;i<n;i++) a+=wf[i]*xf[i]; return a;
}
__attribute__((noinline)) int32_t macInt8(int n) {
  int32_t a=0; for(int i=0;i<n;i++) a+=(int32_t)wq[i]*(int32_t)xq[i]; return a;
}

void medir(uint32_t mhz,int n) {
  if(!setCpuFrequencyMhz(mhz)) {
    Serial.printf("%lu MHz no soportados\n",(unsigned long)mhz); return;
  }
  delay(30);
  uint32_t c0=ESP.getCycleCount(); int64_t t0=esp_timer_get_time();
  for(int r=0;r<REPS;r++){sumideroF=macFloat(n); asm volatile("" ::: "memory");}
  int64_t tf=esp_timer_get_time()-t0; uint32_t cf=ESP.getCycleCount()-c0;
  c0=ESP.getCycleCount(); t0=esp_timer_get_time();
  for(int r=0;r<REPS;r++){sumideroQ=macInt8(n); asm volatile("" ::: "memory");}
  int64_t tq=esp_timer_get_time()-t0; uint32_t cq=ESP.getCycleCount()-c0;
  float total=(float)n*REPS;
  Serial.printf("%3u MHz N=%4d | float32 %8.2f ns/MAC %7.2f ciclos/MAC | int8 %8.2f ns/MAC %7.2f ciclos/MAC\n",
    (unsigned)getCpuFrequencyMhz(),n,tf*1000.0f/total,cf/total,tq*1000.0f/total,cq/total);
}

void benchmark() {
  Serial.println(F("\n--- PARTE C: BENCHMARK MAC ---"));
  randomSeed((uint32_t)esp_timer_get_time());
  for(int i=0;i<MAX_N;i++){
    wf[i]=(float)random(-1000,1000)/1000.0f; xf[i]=(float)random(-1000,1000)/1000.0f;
    wq[i]=(int8_t)random(-128,128); xq[i]=(int8_t)random(-128,128);
  }
  Serial.println(F("Configuracion | float32 e int8: ns/MAC y ciclos/MAC"));
  medir(240,1024); medir(160,1024); medir(80,1024);
  medir(240,256); medir(240,4096);
  setCpuFrequencyMhz(240);
  Serial.printf("Sumideros: %f / %ld\n",(double)sumideroF,(long)sumideroQ);
  Serial.println(F("En Wokwi, los tiempos son orientativos del simulador."));
}

void ejecutarOpcion(char op) {
  switch(op) {
    case '1': plataforma(); break;
    case '2': iniciarSuperlazo(1); return;
    case '3': iniciarSuperlazo(2); return;
    case '4': iniciarSuperlazo(3); return;
    case '5': benchmark(); break;
    case '6':
      Serial.println(F("Parte D requiere Raspberry Pi/SBC con Linux, SSH, Python y NumPy."));
      Serial.println(F("Wokwi no emula Raspberry Pi OS ni sustituye esa medicion."));
      break;
  }
  menu();
}

void setup() {
  Serial.begin(115200); delay(1200);
  Serial.println(F("Practica 1 - Firmware integrado ESP32"));
  menu();
}
void loop() {
  if(modo!=0) { superlazo(); return; }
  if(Serial.available()) {
    char op=0;
    while(Serial.available()) {
      char c=(char)Serial.read();
      if(c>='1' && c<='6') {op=c; break;}
    }
    if(op) ejecutarOpcion(op);
  }
}
