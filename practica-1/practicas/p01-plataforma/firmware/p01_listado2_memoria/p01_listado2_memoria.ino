/*
  Práctica 1 - Listado 2: ubicación del arreglo de pesos (16 KiB)
  Cambia MEMORY_TEST, compila y analiza el ELF con "xtensa-esp32-elf-size -A".
    1 = const inicializado              -> .flash.rodata esperado (variante a)
    2 = global inicializado, no const   -> .dram0.data  esperado (variante b)
    3 = global sin inicializar          -> .dram0.bss   esperado (variante c)
  La ubicación real se confirma con ELF/MAP/size; la dirección impresa solo
  es un indicio (flash mapeada 0x3F40xxxx, DRAM 0x3FFBxxxx).
*/
#include <Arduino.h>
#include <stdint.h>

#define MEMORY_TEST 1

#if MEMORY_TEST == 1
const int8_t pesos[16384] = {1, 2, 3};
#elif MEMORY_TEST == 2
int8_t pesos[16384] = {1, 2, 3};
#elif MEMORY_TEST == 3
int8_t pesos[16384];
#else
#error "MEMORY_TEST debe ser 1, 2 o 3"
#endif

volatile int8_t lectura = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println();
  Serial.println("=== PRACTICA 1 / LISTADO 2: MEMORIA ===");
  // Lectura con indice variable: evita que el enlazador descarte el arreglo.
  lectura = pesos[(uint32_t)micros() % 16384U];
  Serial.printf("MEMORY_TEST=%d | direccion de pesos=%p | lectura=%d\n",
                MEMORY_TEST, (const void *)pesos, (int)lectura);
  Serial.printf("Heap libre: %u | bloque maximo: %u bytes\n",
                (unsigned)ESP.getFreeHeap(), (unsigned)ESP.getMaxAllocHeap());
  Serial.printf("Sketch: %u bytes\n", (unsigned)ESP.getSketchSize());
}

void loop() {}
