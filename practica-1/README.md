# Práctica 1 – Plataforma de desarrollo: microcontrolador, toolchain y primer firmware

ESCOM-IPN · Ingeniería en Inteligencia Artificial · Aplicaciones de IA en Sistemas Embebidos · Grupo 7BM1 · Fecha: 14 de diciembre de 2026

> **Estado de la entrega.** Las Tablas 4 y 7, las iteraciones por segundo de la Tabla 6 y la gráfica usan salidas reales del simulador Wokwi
> (orientativas, no de placa física). Las celdas **PENDIENTE** (Tabla 5, periodo del LED de la Tabla 6, Tabla 8, `size -A`, SBC,
> evidencias físicas) requieren mediciones que aún no se han hecho; no se rellenan con valores supuestos.

## 1. Integrantes y roles

| Integrante | Rol |
|---|---|
| González Chamorro Fabio David | Firmware y memoria: Listados 1 y 2, extracción de secciones con `size -A` |
| Pinales Quirino Evelyn Julyed | Superlazo y evidencias: Listado 3, medición del periodo del LED, fotos y video |
| Sarabia Moreno Carlos Alfonso | SBC: configuración (SSH, venv, NumPy) y benchmark Python/NumPy |
| Leyva López Daniel | Benchmark MAC: Listado 4, gráfica ns/MAC y redacción del README |

## 2. Objetivo

Configurar y verificar la cadena de herramientas para un ESP32, compilar y ejecutar un primer
firmware, interpretar el uso de memoria y comparar el comportamiento de un superlazo no bloqueante
y el costo de operaciones multiplicación-acumulación (MAC) en float32 e int8. La práctica también
contempla preparar una computadora de placa única (SBC) con Linux, SSH, Python y NumPy, y comparar
el costo de la MAC en Python puro y NumPy frente al ESP32.

## 3. Plataforma y conexiones

- Placa: ESP32 DevKit V1 (ESP32 clásico). Monitor Serie a 115200 baudios.
- Toolchain: simulador Wokwi (ESP-IDF/SDK v5.5.5 reportado por el firmware). Arduino IDE 2 / PlatformIO local: PENDIENTE (indicar versión).
- SBC: PENDIENTE (modelo, sistema operativo, versión de Python y NumPy).
- Circuito: LED externo verde en serie con una resistencia de 220 Ω, entre el GPIO 2 y GND.
  Los GPIO del ESP32 trabajan a 3.3 V y no toleran 5 V; el LED debe llevar resistencia en serie.

| Elemento | Conexión / configuración |
|---|---|
| ESP32 GPIO 2 | Ánodo del LED a través de resistencia de 220 Ω |
| LED cátodo | GND de la placa |
| Monitor Serie | 115200 baudios |

![Circuito en Wokwi](evidencias/circuito_wokwi.png)

*Figura 1. Diagrama del circuito (Wokwi): GPIO 2 (D2) → 220 Ω → LED verde → GND. El archivo
`firmware/wokwi_integrado/diagram.json` lo reproduce.* Foto del montaje físico: PENDIENTE
(`evidencias/`).

## 4. Desarrollo y problemas

### Organización del firmware

| Carpeta (`firmware/`) | Contenido |
|---|---|
| `p01_listado1_plataforma/` | Datos de hardware, memoria, particiones y MAC Wi-Fi |
| `p01_listado2_memoria/` | Arreglo `pesos` de 16 384 elementos `int8_t`; `MEMORY_TEST` = 1, 2 o 3 |
| `p01_listado3_superlazo/` | Superlazo con `millis()`; `MODO` = 1 (base), 2 (`delay(1)`), 3 (`Serial.printf`) |
| `p01_listado4_mac/` | Benchmark MAC float32/int8 a 240/160/80 MHz y N = 256/1024/4096 |
| `wokwi_integrado/` | Versión del simulador: los listados en un solo sketch con menú + `diagram.json` |

### Prueba de memoria
El arreglo `pesos` tiene 16 384 elementos `int8_t` (16 KiB). `MEMORY_TEST` selecciona:
1) `const` inicializado, ubicación esperada `.flash.rodata`; 2) global inicializado no `const`,
`.dram0.data`; 3) global sin inicializar, `.dram0.bss`. Se cambia el valor y se recompila para cada
variante. La lectura de un índice variable evita que el enlazador descarte el arreglo. La ubicación
real se confirma con el ELF y `datos/extraer_secciones.sh` (`size -A`); el Monitor Serie no la
demuestra por sí solo.

### Superlazo y temporización
El LED cambia de estado cada 250 ms (periodo completo esperado 500 ms, 2 Hz) y el firmware informa
cada segundo el tiempo, las iteraciones del intervalo y el heap libre. Se usa la resta sin signo
`(ahora - tLed)` para tolerar el desbordamiento de `millis()`, y la marca temporal se incrementa por
el periodo (no se iguala a `ahora`) para que el tiempo de ejecución no se acumule como deriva.

### Benchmark MAC
Vectores float e int8 de longitud máxima 4096; producto punto repetido 1000 veces. El resultado se
guarda en variables `volatile` y se usa una barrera del compilador para que el optimizador no
elimine el cálculo. Se reporta ns/MAC y ciclos/MAC. Para ESP32-C3 el máximo es 160 MHz.

### Problemas encontrados
- En Wokwi la DevKit V1 nombra el pin `D2` (no `2`): con `"esp:2"` en `diagram.json` el cable de la
  resistencia no se dibuja. Se corrigió a `"esp:D2"`.

### Limitaciones del simulador
Los tiempos de la Tabla 7 muestran la principal: el simulador no escala el tiempo con la frecuencia de CPU (ver la lectura de la Tabla 7).

Wokwi permite probar la lógica y observar la salida serie, pero sus tiempos no son mediciones de una
placa real, no sustituye la extracción de secciones ELF/MAP del toolchain ni proporciona una
Raspberry Pi con Linux.

## 5. Resultados

Los datos crudos están en `datos/` (salidas del Monitor Serie y de `size -A`) y la salida de la SBC
en `sbc/salida_sbc.txt`.

**Tabla 4. Datos de la plataforma** (salida del firmware en Wokwi, opción 1; `datos/wokwi_opcion1_plataforma.txt`)

| Dato | Firmware | Hoja de datos / referencia | ¿Coincide? / observación |
|---|---|---|---|
| Modelo y revisión del chip | ESP32-D0WDQ6-V3, revisión 300 (v3.0) | ESP32 clásico | Coincide con la plataforma seleccionada |
| Núcleos y frecuencia CPU | 2 núcleos, 240 MHz | ESP32 clásico: 2 núcleos LX6, hasta 240 MHz | Coincide |
| Tamaño de flash | 4 194 304 bytes (4 MB) | Capacidad típica de la DevKit V1 | Coincide |
| Heap total / libre / mínimo libre / bloque máximo (bytes) | 292 040 / 246 020 / 213 948 / 110 580 | Dato dinámico del firmware | Depende del programa cargado |
| PSRAM | 0 bytes | WROOM-32 normalmente no incorpora PSRAM | Coincide |
| Firmware y siguiente partición OTA | Sketch 901 136 bytes; libre para sketch 0 bytes | Esquema de particiones por defecto | El 0 es un valor del simulador, que no expone la tabla de particiones; repetir con el Listado 1 en placa |
| Versión del núcleo / ESP-IDF | ESP-IDF/SDK v5.5.5 | Documentar versión instalada | El sketch de Wokwi no imprime la versión del núcleo Arduino (el Listado 1 sí) |
| MAC Wi-Fi (estación) | 00:00:00:00:00:00 | Identificador de interfaz | No es una MAC real: el simulador no la asigna |

**Tabla 5. Uso de memoria (bytes)** (IDE y `size -A`; no estimar a partir del heap libre)

| Compilación | Programa IDE | Memoria dinámica IDE | .flash.text | .flash.rodata | .dram0.data | .dram0.bss |
|---|---|---|---|---|---|---|
| Listado 1 (base) | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE |
| Listado 2(a) `const` | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE |
| Listado 2(b) sin `const` | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE |
| Listado 2(c) sin inicializar | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE |

**Tabla 6. Superlazo** (Wokwi; `datos/wokwi_superlazo_modo*_fragmento.txt`; error = |periodo medido − 500| / 500 × 100)

| Condición | Periodo LED medido (ms) | Error frente a 500 ms (%) | Iteraciones por segundo |
|---|---|---|---|
| (a) Listado 3 sin `delay()` (`MODO 1`) | PENDIENTE | PENDIENTE | ≈ 71 950 (71 912 a 71 956) |
| (b) Con `delay(1)` (`MODO 2`) | PENDIENTE | PENDIENTE | 1000 |
| (c) `Serial.printf` por iteración (`MODO 3`) | PENDIENTE | PENDIENTE | 464 (una lectura) |

*Lectura de los datos.* Sin `delay()` el lazo gira unas 71 950 veces por segundo (≈ 13.9 µs por iteración en tiempo del
simulador). Con `delay(1)` baja a 1000 iteraciones por segundo, unas 72 veces menos, porque cada vuelta espera 1 ms. Con
`Serial.printf` por iteración baja a 464: cada línea impresa ocupa unos 25 bytes (≈ 11 600 B/s en total) y a 115 200
baudios el puerto transmite cerca de 11 520 B/s (10 bits por byte), por lo que la velocidad del puerto serie es el cuello
de botella. El periodo del LED no se midió todavía: los datos disponibles solo cuentan iteraciones. Para medirlo, poner
`IMPRIMIR_CAMBIOS 1` en el sketch, correr cada modo unos 10 s y ejecutar `datos/periodo_led.py` sobre la salida.

![Superlazo en Wokwi](evidencias/wokwi_superlazo_captura.png)

*Figura 2. Captura de Wokwi con el superlazo activo: LED encendido, circuito con `esp:D2` conectado y el Monitor Serie
con el reporte de iteraciones por segundo.*

**Tabla 7. Costo de la MAC en el ESP32** (Wokwi, opción 5; `datos/wokwi_opcion5_mac.txt`; tiempos del simulador, no de una placa física)

| Configuración | float32 ns/MAC | float32 ciclos/MAC | int8 ns/MAC | int8 ciclos/MAC |
|---|---|---|---|---|
| 240 MHz, N=1024 | 870.36 | 208.89 | 1195.66 | 286.96 |
| 160 MHz, N=1024 | 874.61 | 139.94 | 1198.53 | 191.77 |
| 80 MHz, N=1024 | 881.85 | 70.55 | 1211.74 | 96.94 |
| 240 MHz, N=256 | 875.67 | 210.17 | 1203.24 | 288.78 |
| 240 MHz, N=4096 | 868.15 | 208.36 | 1194.09 | 286.58 |

*Lectura de los datos.* En el simulador, ns/MAC casi no cambia con la frecuencia (≈ 870 ns en float32 y ≈ 1200 ns en int8
de 80 a 240 MHz), mientras que los ciclos/MAC bajan en proporción a la frecuencia. Es lo contrario de lo esperado en una
placa real, donde los ciclos/MAC son aproximadamente constantes y los ns/MAC disminuyen al subir la frecuencia. Esto es
consistente con que Wokwi no escala su reloj simulado con `setCpuFrequencyMhz()`, por lo que estos valores no
representan el costo real de la MAC. Además, int8 resultó ≈ 1.37 veces más lento que float32 en el simulador. Tampoco hay
efecto apreciable del tamaño N (256, 1024, 4096). **Pendiente:** repetir en placa física.

**Tabla 8. Python puro vs NumPy en la SBC** (`sbc/salida_sbc.txt`)

| Implementación | Tipo | N=256 (ns/MAC) | N=1024 (ns/MAC) | N=4096 (ns/MAC) |
|---|---|---|---|---|
| Python puro | float | PENDIENTE | PENDIENTE | PENDIENTE |
| Python puro | int8 | PENDIENTE | PENDIENTE | PENDIENTE |
| NumPy | float32 | PENDIENTE | PENDIENTE | PENDIENTE |
| NumPy | int8 | PENDIENTE | PENDIENTE | PENDIENTE |

**Gráfica obligatoria: ns/MAC vs frecuencia (float32 e int8).** Se genera con datos reales:

```bash
cd datos
python parsear_benchmark.py listado4_mac.txt benchmark_mac.csv
python grafica_ns_mac.py benchmark_mac.csv ../evidencias/grafica_ns_mac_vs_frecuencia.png
```

![ns/MAC vs frecuencia](evidencias/grafica_ns_mac_vs_frecuencia.png)

*Figura 3. ns/MAC vs frecuencia de CPU (N=1024), con los datos de Wokwi de la Tabla 7. Las líneas planas reflejan la limitación del simulador descrita arriba.*

## 6. Análisis y respuestas al cuestionario

> Cada respuesta debe citar los valores propios de las tablas (marcados como *Datos propios*).

**1. ISA del ESP32 y Raspberry Pi.** El ESP32 clásico de la DevKit V1 usa Xtensa LX6 de 32 bits (confirmar el
módulo exacto). Raspberry Pi 4/5 usa Arm (Cortex-A72/A76 según modelo). Ambas siguen principios
RISC, con instrucciones relativamente simples y regulares. Cuando el equipo anfitrión compila para
otra ISA se hace compilación cruzada: el compilador genera instrucciones para el procesador destino,
no para la computadora que ejecuta el IDE. *Datos propios:* el firmware reportó ESP32-D0WDQ6-V3 (revisión 300), 2 núcleos a 240 MHz (Tabla 4). Modelo de la SBC: PENDIENTE.

**2. Ubicación del arreglo `pesos`.** Se espera `.flash.rodata` para `const` inicializado,
`.dram0.data` para global inicializado no `const` y `.dram0.bss` para global sin inicializar o
inicializado en cero. Regla práctica: declarar `const` los pesos constantes de un modelo para
conservarlos en flash y no consumir RAM. *Datos propios:* PENDIENTE (Tabla 5 y archivo MAP).

**3. `tLed` y desbordamiento de `millis()`.** Incrementar `tLed` por el periodo conserva la referencia
de la tarea periódica; asignar `tLed = ahora` incorpora el retraso de ejecución y acumula deriva.
Ejemplo `uint32_t`: t0 = 4 294 967 290, T = 8 y ahora = 4 294 967 292. La resta modular
`ahora − t0` vale 2, por lo que `(ahora − t0) >= T` es falsa, como corresponde: solo han pasado 2 ms.
Pero `t0 + T` desborda y vale 2, y la comparación absoluta `ahora >= t0 + T` resulta verdadera
(4 294 967 292 ≥ 2) aunque no hayan transcurrido 8 ms. Por eso se usa la resta sin signo.
*Datos propios:* el periodo medido del LED sigue PENDIENTE (Tabla 6); el lazo sin `delay()` ejecutó ≈ 71 950 iteraciones por segundo y la marca `tLed += T_LED_MS` evita acumular deriva en ese régimen.

**4. Comparación float32 e int8.** ESP32 clásico y ESP32-S3 tienen soporte de punto flotante;
ESP32-C3 no tiene unidad de punto flotante. Aunque int8 no resulte más rápido en todos los casos,
reduce el almacenamiento de pesos de 4 bytes (float32) a 1 byte (cuatro veces menos) y puede reducir
el tráfico de memoria. *Datos propios (Wokwi):* int8 midió ≈ 1195 ns/MAC contra ≈ 870 ns/MAC de float32 a 240 MHz (Tabla 7), es decir, no fue más rápido en el simulador; la ventaja de 4× en almacenamiento (1 byte contra 4) sí se mantiene. Confirmar en placa física.

**5. Modelo de 300 KB con arena de 120 KB.** Los 300 KB de pesos pueden residir en flash si hay
espacio además del firmware y de las particiones OTA. La arena de 120 KB necesita RAM: puede ser
global en `.dram0.bss` o reservarse del heap, y en este último caso hay que comprobar
`ESP.getMaxAllocHeap()` para saber si existe un bloque contiguo suficiente. *Datos propios:*
el bloque máximo del heap fue de 110 580 bytes (Tabla 4), menor que 120 KB, así que una arena de 120 KB no cabría como un solo bloque dinámico en ese programa y convendría declararla global (`.dram0.bss`).

**6. Modelo de 40 MB.** En el esquema por defecto descrito en la guía, cada partición OTA de
aplicación mide aproximadamente 1.25 MiB (1 310 720 bytes), que es el límite para firmware más
modelo. Un modelo de 40 MB no cabe en la flash típica de 4 MB del WROOM-32. La conclusión definitiva
requiere los valores reales y el esquema de particiones. *Datos propios:* la flash reportada es de 4 MB (Tabla 4); 40 MB es diez veces esa capacidad.

**7. ESP32 en C, Python puro y NumPy.** Python puro ejecuta el bucle en el intérprete; NumPy delega
el cálculo en rutinas nativas optimizadas; el ESP32 ejecuta código compilado en el microcontrolador.
La comparación debe usar los resultados medidos y considerar tanto el hardware como la
implementación. *Datos propios:* Tabla 7 (ESP32, Wokwi) disponible; Tabla 8 (SBC): PENDIENTE.

**8. Bootloader y tabla de particiones.** El bootloader de segunda etapa inicializa y carga la
aplicación seleccionada. La tabla de particiones describe la ubicación de bootloader, datos y
aplicaciones, incluidas las OTA. Con el esquema por defecto citado en la guía, las particiones OTA
son de aproximadamente 1.25 MiB cada una. Si el modelo no cabe, se puede elegir un esquema con
partición mayor, reducir o cuantizar el modelo, almacenar parámetros externos o usar una plataforma
con más flash/RAM.

## 7. Conclusiones individuales

**Fabio David González Chamorro.** Con esta práctica comprendí la importancia de conocer las
características del hardware antes de implementar modelos de inteligencia artificial en sistemas
embebidos. Aprendí cómo influye la arquitectura del procesador, la distribución de memoria entre
flash y RAM y la optimización de los modelos mediante tipos de datos como int8. También comprendí la
importancia de utilizar correctamente `millis()` para evitar errores por desbordamiento y mantener
tareas periódicas estables. Finalmente, identifiqué las limitaciones de almacenamiento y
procesamiento del ESP32 frente a plataformas más potentes.

**Carlos Alfonso Sarabia Moreno.** La práctica me permitió comprender mejor cómo funciona el entorno
de desarrollo para microcontroladores y la importancia de la compilación cruzada. Aprendí que no
basta con que un programa compile correctamente, sino que también es necesario considerar la memoria
disponible y los recursos del dispositivo donde se ejecutará. Además, pude identificar las
diferencias entre utilizar código en C, Python puro y NumPy para realizar operaciones
computacionales.

**Evelyn Julyed Pinales Quirino.** Durante esta práctica aprendí a identificar las características
principales de los procesadores ESP32 y Raspberry Pi, así como sus diferencias en arquitectura y
capacidad de procesamiento. También comprendí cómo se organiza la memoria de un microcontrolador y
por qué es importante declarar correctamente las variables y constantes. Considero que estos
conocimientos son fundamentales para desarrollar aplicaciones de inteligencia artificial eficientes
en dispositivos con recursos limitados.

**Daniel Leyva López.** Con el desarrollo de esta práctica comprendí la importancia del bootloader y
la tabla de particiones en el funcionamiento de un ESP32. Identifiqué que el almacenamiento
disponible no es el único factor que determina si un modelo puede ejecutarse, ya que también se
necesita suficiente memoria RAM para procesar sus operaciones. Asimismo, aprendí que técnicas como la
cuantización permiten reducir el tamaño de los modelos y facilitar su implementación en sistemas
embebidos.

## 8. Uso de IA

- **Herramienta:** Claude (Anthropic).
- **Uso:** apoyo para organizar el reporte según la guía, redactar borradores del firmware y de los scripts de
  `sbc/` y `datos/`, y revisar errores del reporte (secuencias `\\n` en el código, pin `esp:D2` en `diagram.json`).
- **Verificación:** el equipo ejecutó el firmware en Wokwi y las Tablas 4 y 7 y las iteraciones por segundo de la
  Tabla 6 provienen de esas corridas; los valores se copiaron de la salida del Monitor Serie. Los scripts de Python se
  ejecutaron con datos de prueba antes de usarlos con los datos reales. Queda pendiente la compilación en el IDE local,
  `size -A` y la SBC.

## 9. Referencias

- Lee, E. A. y Seshia, S. A. (2017). *Introduction to Embedded Systems: A Cyber-Physical Systems Approach* (2.ª ed.). MIT Press. Caps. 8 y 9. https://leeseshia.org/
- White, E. (2024). *Making Embedded Systems* (2.ª ed.). O'Reilly.
- Warden, P. y Situnayake, D. (2019). *TinyML*. O'Reilly.
- Espressif Systems. ESP32 Series Datasheet y ESP-IDF Programming Guide (Application Startup Flow y Partition Tables). https://docs.espressif.com/
- Espressif Systems. Documentación Arduino-ESP32. https://docs.espressif.com/projects/arduino-esp32/
- Raspberry Pi Ltd. Documentación de Raspberry Pi OS. https://www.raspberrypi.com/documentation/
- Guía de laboratorio: Aplicaciones de IA en Sistemas Embebidos, Grupo 7BM1, Práctica 1, semestre 27/1.
