---
title: "Detector acústico de eventos con inferencia en el borde"
subtitle: "Proyecto integrador · Reporte final"
author:
  - "González Chamorro Fabio David"
  - "Leyva López Daniel"
  - "Pinales Quirino Evelyn Julyed"
  - "Sarabia Moreno Carlos Alfonso"
date: "Aplicaciones de IA en Sistemas Embebidos · Grupo 7BM1 · Semestre 27/1 · ESCOM-IPN · Diciembre 2026"
lang: es
---

# Resumen

Este proyecto presenta un dispositivo que escucha el ambiente con un micrófono y detecta
tres eventos sonoros de interés para la seguridad de una casa: **vidrio roto**, **ladrido**
y **alarma** (despertador o sirena). Todo lo demás lo trata como **fondo**. La clasificación se
hace en el propio dispositivo con una red neuronal convolucional pequeña (39 796 parámetros),
entrenada desde cero sobre espectrogramas log-mel con el dataset público ESC-50 y cuantizada a
INT8 con ONNX Runtime. El modelo final pesa **54.1 KB**, clasifica una ventana de 1 s en
**0.74 ms** en promedio (preprocesamiento más red, con un hilo) y logra una exactitud de
**0.909** sobre el conjunto de prueba. En un escenario de audio continuo de cinco minutos con 27
eventos, el dispositivo detectó 16 con 4 falsas alarmas (**precisión 0.80, recall 0.59**). La
debilidad principal son los golpes de vidrio de menos de 1.5 s. Por falta de hardware, el
dispositivo se validó en simulación sobre una PC, con el mismo código que correría en una
Raspberry Pi.

# 1. Problema y usuarios

## 1.1 Problema

Muchas situaciones de riesgo en una casa o negocio se reconocen primero por el sonido: una
ventana que se rompe en un intento de robo, una alarma de humo o un despertador que suena sin
que nadie lo apague, o un perro que ladra de forma insistente porque algo pasa. Las cámaras
resuelven parte del problema, pero tienen tres limitaciones: no ven a través de paredes, son
caras y, sobre todo, **graban imágenes de las personas**, lo que es invasivo para la
privacidad.

Un detector acústico resuelve estas limitaciones si cumple dos condiciones. Primero, debe
funcionar **sin enviar el audio a la nube**: el audio de una casa es información sensible, y
depender de internet introduce latencia y fallas. Segundo, debe ser **barato y de bajo
consumo** para poder dejarse encendido todo el tiempo. Por eso el problema es un caso natural
de **inferencia en el borde**: el modelo debe correr en el propio dispositivo, y hacia afuera
solo debe salir una notificación corta ("vidrio roto, 03:12, confianza 0.83").

## 1.2 Usuarios

- **Personas que viven solas, adultos mayores y personas con discapacidad auditiva**, que
  necesitan un aviso visual o en el celular cuando suena una alarma o hay un ruido de riesgo.
- **Dueños de casas y pequeños comercios**, que quieren un aviso de posible intrusión (vidrio
  roto) sin instalar cámaras.
- **Dueños de mascotas**, que quieren saber si su perro ladra de forma prolongada mientras no
  están.

## 1.3 Requisitos del dispositivo

| Requisito | Meta | Cómo se cumple |
|---|---|---|
| Inferencia en el dispositivo | 100 % local | CNN en ONNX Runtime; el audio no sale del equipo |
| Tiempo de respuesta | < 1 s desde el evento | Ventana de 1 s cada 0.5 s; inferencia < 1 ms |
| Tamaño del modelo | < 100 KB (cabe en un MCU) | 54.1 KB en INT8 |
| Pocas falsas alarmas | Precisión por evento ≥ 0.8 | Clase fondo con negativos difíciles y umbral elegido en validación |
| Bajo cómputo en reposo | No inferir en silencio | Compuerta de energía (-55 dBFS) |

# 2. Arquitectura del dispositivo

## 2.1 Diagrama de bloques

![Diagrama de bloques del dispositivo. El audio nunca sale del equipo: solo el evento detectado.](figuras/fig1_diagrama_bloques.png){width=100%}

El flujo es el siguiente:

1. El **micrófono** entrega audio mono a 16 kHz en bloques de 0.5 s (8000 muestras).
2. Un **búfer circular** conserva el último segundo. Cada 0.5 s se analiza una ventana nueva
   de 1 s, con 50 % de traslape para no partir un evento entre dos ventanas.
3. Una **compuerta de energía** calcula el nivel RMS de la ventana. Si está por debajo de
   -55 dBFS (silencio), la ventana se marca como fondo **sin ejecutar el modelo**, lo que
   ahorra CPU y energía.
4. Se calcula el **espectrograma log-mel** (40 bandas × 98 tramas) con NumPy.
5. La **CNN INT8** devuelve cuatro probabilidades: fondo, vidrio roto, ladrido y alarma.
6. La **lógica de decisión** dispara un evento si alguna clase de evento alcanza 0.5 y esa
   clase no se notificó en los últimos 3 s (periodo refractario).
7. La **acción** consiste en activar el buzzer o el LED, registrar el evento en CSV y emitir una
   notificación JSON. Ese JSON es lo único que se enviaría a la nube (por ejemplo por MQTT o
   Telegram).

## 2.2 Hardware propuesto y conexiones

El diseño está pensado para una **Raspberry Pi 4** con micrófono USB. Como el equipo no contó
con hardware, el sistema se validó en una PC que simula el dispositivo (sección 4.3). Las
conexiones para el montaje real son:

| Elemento | Conexión | Notas |
|---|---|---|
| Micrófono USB | Puerto USB | Opción más simple; se usa con `--mic` |
| Micrófono I2S INMP441 (alternativa) | VDD→3.3 V (pin 1), GND (pin 6), SCK→GPIO18 (pin 12), WS→GPIO19 (pin 35), SD→GPIO20 (pin 38), L/R→GND | Funciona **solo a 3.3 V** |
| Buzzer activo de 5 V | GPIO17 (pin 11) → 1 kΩ → base de un 2N2222; buzzer entre 5 V y colector; emisor a GND | El transistor evita sacar corriente del GPIO |
| LED de alerta | GPIO27 (pin 13) → 330 Ω → LED → GND | Revisar la polaridad (ánodo al resistor) |
| Alimentación | Fuente oficial USB-C de 5 V 3 A | Verificar voltaje y polaridad antes de energizar |

**Costo estimado** (precios de referencia en México): Raspberry Pi 4 de 2 GB, unos \$1 200;
micrófono USB, unos \$150; buzzer, LED, transistor y resistencias, unos \$50; fuente, unos \$200.
**Total aproximado: \$1 600 MXN.** El modelo pesa 54 KB, así que en una versión de menor costo
podría migrarse a un ESP32-S3 (unos \$250) con TFLite Micro.

## 2.3 Software

| Módulo | Función |
|---|---|
| `features.py` | Log-mel en NumPy; **el mismo código** se usa para entrenar y para inferir |
| `prepare_data.py` | Arma las 4 clases a partir de ESC-50 y las parte por folds |
| `model.py` y `train.py` | Definición y entrenamiento de la CNN (en la PC) |
| `export_model.py` | De PyTorch a ONNX FP32 y cuantización estática INT8 |
| `classifier.py` | Inferencia con ONNX Runtime y lógica de detección |
| `main.py` | Ciclo del dispositivo: micrófono o WAV → detección → acción |
| `make_scenario.py`, `sweep_threshold.py`, `evaluate.py` | Escenarios de prueba, elección del umbral y mediciones |
| `tests/test_logica.py` | 7 pruebas unitarias del preprocesamiento y la lógica de decisión |

Usar el mismo código de preprocesamiento en el entrenamiento y en la inferencia fue una
decisión deliberada. Una fuente común de errores en sistemas embebidos es entrenar con una
biblioteca (por ejemplo librosa) y desplegar con otra implementación que calcula las
características de forma ligeramente distinta. Eso degrada la exactitud sin dar ningún error
visible.

# 3. Dataset y entrenamiento

## 3.1 Origen de los datos

Se usó **ESC-50** [1]: 2000 grabaciones de 5 s en 50 clases de sonidos ambientales,
etiquetadas a mano a partir de Freesound y repartidas en 5 *folds*. Su licencia es CC BY-NC
3.0, que permite el uso académico. Las clases del dispositivo se formaron así:

| Clase | Clases de ESC-50 | Clips |
|---|---|---|
| vidrio_roto | glass_breaking | 40 |
| ladrido | dog | 40 |
| alarma | clock_alarm, siren | 80 |
| fondo | 16 clases de sonidos de casa y calle (lista abajo) | 640 |

Las clases de fondo son: rain, footsteps, keyboard_typing, door_wood_knock, laughing,
vacuum_cleaner, clock_tick, washing_machine, wind, can_opening, pouring_water, cat, clapping,
coughing, car_horn y door_wood_creaks. La clase **fondo** no es aleatoria: se eligieron **negativos difíciles**, es decir, sonidos de
casa y calle que se parecen a los eventos. Por ejemplo, golpes de puerta, aplausos o abrir una
lata pueden confundirse con vidrio; un gato o risas, con un ladrido; un claxon o una
aspiradora, con una alarma. Si el modelo no ve estos sonidos al entrenar, los confunde en la
práctica.

## 3.2 Preprocesamiento y etiquetado

1. Cada clip se convierte a mono y se remuestrea de 44.1 kHz a **16 kHz**. Esa resolución basta
   para los eventos de interés y reduce el cómputo a un tercio.
2. Se corta en **ventanas de 1 s** con salto de 0.5 s. En los eventos de entrenamiento el salto
   es de 0.25 s, para tener más ejemplos de clases con pocos clips.
3. **Etiqueta por ventana.** Un clip de 5 s de vidrio roto suele tener el golpe en solo 1 s; el
   resto es silencio o ruido. Por eso, en los clips de eventos solo llevan la etiqueta del evento
   las ventanas con energía cercana a la máxima del clip (a menos de 12 dB) y por encima de
   -50 dBFS. Las ventanas silenciosas se etiquetan como fondo.
4. **Características.** El espectrograma log-mel usa tramas de 25 ms (400 muestras, ventana de
   Hann), salto de 10 ms, FFT de 512 puntos y 40 filtros mel entre 20 Hz y 8 kHz. Luego se toma
   el logaritmo en dB y se normaliza con la media y la desviación del entrenamiento. El
   resultado es una "imagen" de 40 × 98 por ventana (figura 2).

![Espectrogramas log-mel de ventanas de prueba. La alarma muestra armónicos horizontales estables, el vidrio un golpe de banda ancha y el ladrido pulsos cortos con estructura armónica.](figuras/fig2_espectrogramas.png){width=100%}

## 3.3 Partición

Se usaron los **folds oficiales** de ESC-50. Las grabaciones que provienen del mismo archivo
de origen están siempre en el mismo fold, así que no hay fuga de información entre las
particiones.

| Partición | Folds | fondo | vidrio_roto | ladrido | alarma | Uso |
|---|---|---|---|---|---|---|
| Entrenamiento | 1, 2, 3 | 3921 | 117 | 294 | 756 | Ajustar pesos |
| Validación | 4 | 1220 | 28 | 58 | 134 | Elegir la época y el umbral |
| Prueba | 5 | 1226 | 17 | 56 | 141 | Solo reportar |

*(Número de ventanas de 1 s.)*

El desbalance es fuerte: hay unas 33 ventanas de fondo por cada ventana de vidrio roto. Es
realista, porque en la vida diaria casi todo el tiempo es "fondo", pero obliga a tomar las
medidas de la sección 3.5.

## 3.4 Modelo

Se diseñó una CNN pequeña pensada para el borde:

| Capa | Salida | Parámetros |
|---|---|---|
| Entrada (log-mel) | 1 × 40 × 98 | — |
| Conv 3×3 (16) + BN + ReLU + MaxPool 2 | 16 × 20 × 49 | 176 |
| Conv 3×3 (32) + BN + ReLU + MaxPool 2 | 32 × 10 × 24 | 4 672 |
| Conv 3×3 (48) + BN + ReLU + MaxPool 2 | 48 × 5 × 12 | 13 920 |
| Conv 3×3 (48) + BN + ReLU | 48 × 5 × 12 | 20 832 |
| Promedio global + Dropout 0.3 + Lineal | 4 | 196 |
| **Total** | | **39 796** |

El **promedio global** (*global average pooling*) sustituye a las capas densas grandes, que en
una CNN clásica concentran la mayoría de los parámetros. Las capas BatchNorm se fusionan con
las convoluciones al exportar, así que no agregan costo en inferencia.

## 3.5 Entrenamiento

- **Optimizador:** AdamW (tasa máxima de 3×10⁻³, *weight decay* de 10⁻³) con programación
  *OneCycle*; 40 épocas de 60 lotes de 64 ventanas; *label smoothing* de 0.05.
- **Composición de los lotes:** 40 % fondo y 20 % de cada evento. Con lotes perfectamente
  balanceados (25 % por clase), el modelo clasificaba como evento el **20 %** de las ventanas de
  fondo (sobre todo aspiradora → alarma y lluvia → vidrio). Subir el fondo al 40 % bajó ese
  error al 7 %.
- **Aumentación en línea:** ganancia aleatoria de -12 a +6 dB (micrófono cerca o lejos),
  desplazamiento temporal de ±0.25 s y, en el 50 % de los casos, mezcla con una ventana de fondo
  a una SNR de 5 a 25 dB. Con esto el modelo aprende a reconocer eventos sobre ruido.
- **Selección del modelo:** se guardó la época con mejor **F1 macro en validación**. El F1 macro
  castiga tanto las falsas alarmas como los eventos perdidos y no se deja engañar por la clase
  mayoritaria, como sí pasa con la exactitud simple.

![Curva de entrenamiento. Se eligió la época 21 (F1 macro en validación = 0.872). La validación oscila porque las clases de evento tienen pocas ventanas.](figuras/fig3_entrenamiento.png){width=82%}

El entrenamiento tardó unos 6 minutos en CPU. Las oscilaciones de la figura 3 se deben a que
el conjunto de validación tiene solo 28 ventanas de vidrio: un par de errores mueve mucho el
F1. Por eso conviene elegir la mejor época en lugar de quedarse con la última.

# 4. Optimización del modelo y despliegue

## 4.1 Exportación y cuantización

El modelo se exportó de PyTorch a **ONNX** (opset 17) y se cuantizó con la **cuantización
estática** de ONNX Runtime:

- **Pesos:** INT8 con signo, **por canal**. Cada filtro tiene su propia escala, lo que reduce el
  error frente a usar una sola escala por capa.
- **Activaciones:** UINT8 por tensor, con escala y punto cero calculados en una **calibración**
  con 300 ventanas del conjunto de **entrenamiento**, balanceadas por clase. Nunca se usaron
  datos de prueba para calibrar.
- **Formato QDQ**, en el que se insertan nodos de cuantización y descuantización.

La cuantización representa cada valor real $x$ como un entero $q$ con
$x \approx s\,(q - z)$, donde $s$ es la escala y $z$ el punto cero. La calibración busca los
valores de $s$ y $z$ que cubren el rango real de cada activación.

## 4.2 Despliegue

En el dispositivo solo se instalan `onnxruntime`, `numpy`, `scipy`, `soundfile` y `psutil`
(más `sounddevice` para el micrófono real). PyTorch **no** es necesario en el dispositivo. Los
pasos exactos para Raspberry Pi están en el `README.md` del repositorio:

```
sudo apt install -y python3-venv libportaudio2
pip install -r requirements.txt sounddevice
python src/main.py --mic --device <índice>
```

## 4.3 Simulación del dispositivo

Sin hardware disponible, el micrófono se simuló con **escenarios de audio continuo**
generados por `make_scenario.py`. Cada escenario tiene 5 minutos de fondo continuo (clips de
fondo concatenados a volumen moderado) con 27 eventos insertados cada 9–13 s en tiempos
conocidos. Cada evento se mezcla a una SNR aleatoria de 5 a 20 dB, medida por energía contra
el fondo del mismo tramo. Se generaron dos escenarios:

- **Validación** (clips del fold 4): para elegir el umbral.
- **Prueba** (clips del fold 5): evaluado **una sola vez**, con la configuración ya fija.

El programa procesa el escenario exactamente igual que procesaría el micrófono: en bloques de
0.5 s, con la misma lógica de búfer y decisión. Con `--realtime` lo hace además al ritmo real.

# 5. Resultados

Todas las mediciones se hicieron en una PC x86-64 (Intel Xeon a 2.1 GHz, 2 núcleos) con ONNX
Runtime 1.29 usando **un hilo**, y se pueden reproducir con `python src/evaluate.py`. **No son
mediciones en Raspberry Pi**; la sección 5.5 discute cómo se trasladarían.

## 5.1 Exactitud por ventana (conjunto de prueba, 1440 ventanas)

| Modelo | Exactitud | Exactitud balanceada | F1 macro |
|---|---|---|---|
| FP32 | 0.904 | 0.876 | 0.768 |
| **INT8** | **0.909** | **0.876** | **0.775** |

Las predicciones de FP32 e INT8 coinciden en el **99.2 %** de las ventanas: la cuantización
no degradó el modelo.

| Clase (INT8) | Precisión | Recall | F1 | Ventanas |
|---|---|---|---|---|
| fondo | 0.964 | 0.927 | 0.946 | 1226 |
| vidrio_roto | 0.410 | 0.941 | 0.571 | 17 |
| ladrido | 0.907 | 0.875 | 0.891 | 56 |
| alarma | 0.637 | 0.759 | 0.693 | 141 |

![Matriz de confusión del modelo INT8 en prueba (conteos y porcentaje por fila).](figuras/fig4_confusion.png){width=45%}

La matriz de confusión (figura 4) muestra que **casi todos los errores son entre un evento y el
fondo, no entre eventos**. Ninguna de las 214 ventanas de evento se confundió con otro evento. Los
errores más frecuentes son 61 ventanas de fondo marcadas como alarma (sonidos tonales
sostenidos como la aspiradora o la lavadora) y 34 ventanas de alarma marcadas como fondo
(sirenas lejanas o tramos débiles del despertador). La precisión baja del vidrio (0.41) no
significa que el modelo sea malo con el vidrio: hay muy pocas ventanas reales de vidrio (17), así
que 23 falsos positivos entre 1226 ventanas de fondo pesan mucho en esa métrica.

## 5.2 Detección en flujo continuo

Por ventana, la exactitud dice poco sobre la experiencia real del usuario. Lo que importa es
**cuántos eventos reales se detectan** y **cuántas falsas alarmas recibe**. Para medirlo, una
alerta cuenta como correcta si es de la clase correcta y cae entre 0.5 s antes del inicio y
1.5 s después del fin del evento real. Una segunda alerta del mismo evento cuenta como
duplicado.

**Elección del umbral (escenario de validación):**

![Barrido del umbral en el escenario de validación. Se eligió 0.5: empata en F1 con 0.4 pero no genera alertas duplicadas.](figuras/fig5_umbral.png){width=55%}

| Umbral | Aciertos | Falsas alarmas | Precisión | Recall | F1 |
|---|---|---|---|---|---|
| 0.4 | 15/27 | 0 | 1.00 | 0.556 | 0.714 |
| **0.5** | **15/27** | **0** | **1.00** | **0.556** | **0.714** |
| 0.6 | 14/27 | 0 | 1.00 | 0.519 | 0.683 |
| 0.7 | 12/27 | 0 | 1.00 | 0.444 | 0.615 |
| 0.8 | 9/27 | 0 | 1.00 | 0.333 | 0.500 |

También se probó **suavizar** las probabilidades (promediar 2 ventanas consecutivas). El F1
máximo bajó a 0.65, porque el promedio diluye los eventos cortos. Por eso la configuración final
no usa suavizado.

**Resultado final (escenario de prueba, evaluado una sola vez):**

| Métrica | Valor |
|---|---|
| Eventos detectados | **16 de 27 → recall 0.593** |
| Falsas alarmas | **4 → precisión 0.800** |
| Duplicados | 1 |
| F1 por evento | **0.681** |

Por clase, el desempeño en el escenario de prueba fue:

| Clase | Detectados | Falsas alarmas |
|---|---|---|
| vidrio_roto | 3/9 | 1 |
| ladrido | 7/9 | 1 |
| alarma | 6/9 | 2 |

![Fracción de eventos detectados según la SNR y la duración del evento (escenario de prueba).](figuras/fig6_recall_condicion.png){width=62%}

![Cuadro del video de la demo: espectrograma, eventos reales (franja de color), probabilidades por clase y alerta emitida.](figuras/fig7_demo.png){width=68%}

## 5.3 Latencia

| Modelo | Log-mel | Red | Total (media) | Total (p95) |
|---|---|---|---|---|
| FP32 | 0.44 ms | 0.24 ms | 0.68 ms | 0.97 ms |
| **INT8** | **0.44 ms** | **0.30 ms** | **0.74 ms** | **0.90 ms** |

*(Media de 300 inferencias después de 20 de calentamiento.)*

El sistema analiza una ventana cada 500 ms y tarda menos de 1 ms en procesarla, así que usa
**menos del 0.2 % del tiempo disponible**. En la demo procesó 300 s de audio en 1.1 s (**274
veces más rápido que el tiempo real**). Además, la compuerta de silencio evitó ejecutar el
modelo en 154 de 599 ventanas (**26 %**).

## 5.4 Memoria

| Modelo | Archivo | RAM de la sesión ONNX Runtime |
|---|---|---|
| FP32 | 157.8 KB | 13.3 MB |
| **INT8** | **54.1 KB** | **13.2 MB** |

El proceso completo usa unos 172 MB de RAM, de los cuales casi todo es el intérprete de Python y
las bibliotecas (NumPy, SciPy, ONNX Runtime). El modelo en sí es una fracción mínima.

## 5.5 Análisis

**Efecto de la cuantización.** INT8 redujo el archivo **2.9 veces** (157.8 → 54.1 KB) sin
perder exactitud. Sin embargo, **no fue más rápido en esta PC** (0.30 contra 0.24 ms en la red),
y la RAM de la sesión prácticamente no cambió. Hay dos razones. Primero, el modelo es tan
pequeño que el costo de cuantizar y descuantizar las activaciones en el formato QDQ pesa más
que el ahorro en las convoluciones, y las CPU x86 modernas ya son muy rápidas en punto flotante.
Segundo, la RAM la domina el *runtime*, no los pesos. La ventaja real de INT8 aparece en un
**microcontrolador**: en un ESP32-S3, 54 KB caben en la SRAM interna y las operaciones enteras
con instrucciones SIMD son mucho más baratas que las de punto flotante. Ese es el camino
natural para abaratar el dispositivo, y debe verificarse en hardware.

**El cuello de botella es el preprocesamiento.** El log-mel tarda más que la red (0.44 contra
0.30 ms). En un MCU conviene implementar la FFT con una biblioteca optimizada (CMSIS-DSP o
ESP-DSP) en lugar de portar el código de NumPy tal cual.

**El fondo define la utilidad del dispositivo.** Un detector con muchas falsas alarmas se
apaga a los dos días. El cambio en la composición de los lotes (de 25 % a 40 % de fondo) y el uso
de negativos difíciles bajaron las falsas alarmas por ventana del 20 % al 7 %. En flujo continuo
la precisión quedó entre 0.80 (prueba) y 1.00 (validación). El precio de esta decisión es un
recall moderado. Para un dispositivo de seguridad es discutible si conviene sacrificar recall
por precisión, y el umbral permite moverse entre ambos extremos (figura 5).

**El vidrio corto es el punto débil.** Por ventana aislada, el recall del vidrio es 0.94. En flujo
continuo, en cambio, solo se detectaron 3 de 9 golpes de menos de 1.5 s, contra 13 de 18 eventos
largos (figura 6). La explicación más probable es que un golpe de 0.3 s ocupa poco de una
ventana de 1 s, y cuando se mezcla con fondo su firma de banda ancha se confunde con ruidos
como la lluvia. Además, solo hay 40 clips de vidrio. Contra lo esperado, la SNR influyó menos
que la duración: de 5 a 10 dB se detectó la mitad de los eventos, y de 15 a 20 dB, el 60 %.

**Validez de las mediciones.** Los escenarios son mezclas sintéticas de grabaciones de
Freesound. Un micrófono barato en una habitación real agrega reverberación, ruido eléctrico y
una respuesta en frecuencia distinta, así que el desempeño con micrófono real puede ser menor.
La prueba con micrófono real está asignada en la bitácora.

# 6. Trabajo futuro

1. **Validación en hardware:** montar el sistema en la Raspberry Pi 4, medir latencia, RAM y
   **consumo energético** (con un medidor USB en línea), y probarlo con eventos reales
   reproducidos a distintas distancias.
2. **Mejorar la detección de vidrio corto:** ventanas de 0.5 s o detección en dos etapas (un
   detector de transitorios activa al clasificador); más datos (FSD50K, AudioSet); y *mixup*
   de eventos sobre fondo durante el entrenamiento, que imite mejor el escenario real.
3. **Adaptación al lugar:** grabar con el micrófono del dispositivo, hacer *fine-tuning* y
   comparar contra el modelo entrenado solo con ESC-50.
4. **Migrar a un microcontrolador:** convertir el modelo a TFLite Micro e implementar el log-mel
   con ESP-DSP en un ESP32-S3, para bajar el costo a unos \$300 y el consumo a menos de 1 W.
5. **Notificaciones reales:** publicar el JSON por MQTT a un servidor local o mandar mensajes de
   Telegram, sin enviar nunca el audio.

# 7. Uso de IA

Conforme a la regla del curso, declaramos el uso de IA generativa:

| Herramienta | Para qué se usó |
|---|---|
| **Claude (Anthropic)** | Generar la primera versión del código (preprocesamiento, modelo, entrenamiento, exportación, cuantización, detector de flujo continuo, scripts de medición y pruebas unitarias), las figuras y la redacción inicial de la documentación y de este reporte |

**Qué revisamos y decidimos nosotros.** Ejecutamos todo el código y obtuvimos cada número del
reporte corriendo los scripts; ninguna métrica se escribió a mano. Las decisiones de diseño
salieron de experimentos que hicimos y documentamos: subir la proporción de fondo al 40 % al
observar las falsas alarmas, descartar el suavizado y elegir el umbral con el escenario de
validación. El modelo es propio: lo entrenamos desde cero y no es un modelo preentrenado de
terceros.

**Regla de oro.** Cada integrante debe poder explicar y modificar en vivo: qué es un log-mel, por
qué se balancean los lotes, qué hace la cuantización estática y la calibración, cómo funcionan
la compuerta de silencio, el umbral y el periodo refractario, y cómo se miden la exactitud, la
latencia y la memoria. En `docs/uso_de_ia.md` hay una lista de ejercicios de modificación en vivo.



\newpage

# 8. Contribución individual

| Integrante | Responsabilidad | Estado |
|---|---|---|
| Sarabia Moreno Carlos Alfonso | Implementación del sistema con apoyo de IA generativa: dataset, modelo, entrenamiento, cuantización, detector, mediciones, pruebas, video de la demo y reporte | Terminado (ver bitácora) |
| González Chamorro Fabio David | Repositorio en GitHub y medición de métricas en una segunda máquina | Asignado; ver bitácora |
| Pinales Quirino Evelyn Julyed | Prueba con micrófono real y registro de aciertos y falsas alarmas | Asignado; ver bitácora |
| Leyva López Daniel | Agregar una clase nueva de ESC-50, reentrenar y comparar | Asignado; ver bitácora |

*Esta tabla se actualiza conforme cada integrante complete su tarea y la registre en la
bitácora con su propio commit.*

# Referencias

[1] K. J. Piczak, "ESC: Dataset for Environmental Sound Classification," en *Proceedings of the
23rd ACM International Conference on Multimedia*, 2015, pp. 1015–1018.

[2] ONNX Runtime, "Quantize ONNX models," documentación oficial, https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html

[3] B. Jacob *et al.*, "Quantization and Training of Neural Networks for Efficient
Integer-Arithmetic-Only Inference," en *Proc. IEEE CVPR*, 2018.

[4] J. Salamon y J. P. Bello, "Deep Convolutional Neural Networks and Data Augmentation for
Environmental Sound Classification," *IEEE Signal Processing Letters*, vol. 24, n.º 3, 2017.

[5] P. Warden y D. Situnayake, *TinyML: Machine Learning with TensorFlow Lite on Arduino and
Ultra-Low-Power Microcontrollers*. O'Reilly, 2019.
