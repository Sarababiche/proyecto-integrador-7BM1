# Resultados: exactitud, latencia y memoria

**Equipo de medición:** Linux x86-64, Intel Xeon a 2.1 GHz, 2 núcleos, ONNX Runtime 1.29 con
1 hilo. Es la PC que simula el dispositivo: **no** es una Raspberry Pi. Al correr
`python src/evaluate.py` en su equipo, la tabla se regenera en `results/metricas.md`.

## 1. Entrenamiento

- CNN de **39 796 parámetros**, entrenada desde cero en 40 épocas de 60 lotes de 64 ventanas
  (40 % fondo y 60 % eventos), con AdamW, OneCycle y *label smoothing* de 0.05.
- Se guardó la época 21, la de mejor F1 macro en validación (**0.872**). La curva completa está
  en `results/entrenamiento.csv`.

## 2. Exactitud por ventana de 1 s (conjunto de prueba, fold 5: 1440 ventanas)

| Modelo | Exactitud | Exactitud balanceada | F1 macro |
|---|---|---|---|
| FP32 | 0.904 | 0.876 | 0.768 |
| **INT8** | **0.909** | **0.876** | **0.775** |

Las predicciones de FP32 e INT8 coinciden en el **99.2 %** de las ventanas.

Por clase (INT8):

| Clase | Precisión | Recall | F1 | Ventanas |
|---|---|---|---|---|
| fondo | 0.964 | 0.927 | 0.946 | 1226 |
| vidrio_roto | 0.410 | 0.941 | 0.571 | 17 |
| ladrido | 0.907 | 0.875 | 0.891 | 56 |
| alarma | 0.637 | 0.759 | 0.693 | 141 |

Matriz de confusión (INT8; filas = real, columnas = predicho):

| | fondo | vidrio | ladrido | alarma |
|---|---|---|---|---|
| **fondo** | 1137 | 23 | 5 | 61 |
| **vidrio** | 1 | 16 | 0 | 0 |
| **ladrido** | 7 | 0 | 49 | 0 |
| **alarma** | 34 | 0 | 0 | 107 |

## 3. Detección en flujo continuo (lo que importa en el dispositivo)

**Elección del umbral** (escenario de validación, fold 4, 5 min, 27 eventos):

| Umbral | Aciertos | Falsas alarmas | Precisión | Recall | F1 |
|---|---|---|---|---|---|
| 0.4 | 15/27 | 0 | 1.00 | 0.556 | 0.714 |
| **0.5** | **15/27** | **0** | **1.00** | **0.556** | **0.714** |
| 0.6 | 14/27 | 0 | 1.00 | 0.519 | 0.683 |
| 0.7 | 12/27 | 0 | 1.00 | 0.444 | 0.615 |
| 0.8 | 9/27 | 0 | 1.00 | 0.333 | 0.500 |

Con suavizado de 2 ventanas el F1 máximo fue de 0.65 (`results/barrido_umbral_suavizado2.md`),
así que se usa **sin suavizado y con umbral 0.5**.

**Resultado final** (escenario de prueba, fold 5, 5 min, 27 eventos, SNR de 5 a 20 dB,
evaluado una sola vez):

| Métrica | Valor |
|---|---|
| Eventos detectados correctamente | **16 de 27 (recall 0.593)** |
| Falsas alarmas | 4 (precisión **0.80**) |
| Alertas duplicadas | 1 |
| **F1 por evento** | **0.681** |

| Clase | Detectados | Falsas alarmas |
|---|---|---|
| vidrio_roto | 3/9 | 1 |
| ladrido | 7/9 | 1 |
| alarma | 6/9 | 2 |

| Condición del evento | Detectados |
|---|---|
| SNR de 5 a 10 dB | 4/8 |
| SNR de 10 a 15 dB | 6/9 |
| SNR de 15 a 20 dB | 6/10 |
| Duración < 1.5 s | **3/9** |
| Duración ≥ 1.5 s | **13/18** |

## 4. Latencia y memoria

| Modelo | Archivo | RAM de la sesión | Log-mel | Modelo | Total (media / p95) |
|---|---|---|---|---|---|
| FP32 | 157.8 KB | 13.3 MB | 0.44 ms | 0.24 ms | 0.68 / 0.97 ms |
| **INT8** | **54.1 KB** | **13.2 MB** | **0.44 ms** | **0.30 ms** | **0.74 / 0.90 ms** |

En la demo de 300 s de audio:
- 445 de 599 ventanas se clasificaron y **154 (26 %) se omitieron por la compuerta de
  silencio**;
- todo se procesó en 1.1 s, es decir, **274 veces más rápido que el tiempo real**;
- la RAM total del proceso fue de 172 MB (la mayor parte es el intérprete de Python y las
  bibliotecas; la sesión del modelo usa unos 13 MB).

## 5. Análisis

1. **Cuantización INT8.** El archivo pasa de 157.8 KB a 54.1 KB (**2.9 veces más pequeño**) y
   la exactitud no baja: es estadísticamente igual, con 99.2 % de predicciones idénticas. En
   esta CPU x86 **no** fue más rápido (0.30 contra 0.24 ms). El modelo es tan pequeño que el
   costo de cuantizar y descuantizar las activaciones (formato QDQ de ONNX Runtime) pesa más
   que el ahorro en las convoluciones, y la RAM la domina el *runtime*, no los pesos. La
   ventaja de INT8 aparece en un microcontrolador (ESP32-S3 con TFLite Micro, por ejemplo),
   donde 54 KB caben en la SRAM y las operaciones enteras son mucho más baratas que las de
   punto flotante. Esto se debe verificar en el hardware real.
2. **El costo dominante es el log-mel (0.44 ms), no la red (0.30 ms).** Para un MCU conviene
   implementar la FFT con CMSIS-DSP.
3. **El fondo es la clase crítica.** Con lotes balanceados 25/25/25/25, el 20 % de las ventanas
   de fondo se clasificaban como evento (aspiradora → alarma, lluvia → vidrio). Al subir el
   fondo a 40 % de cada lote bajó a 7 %, y en el flujo continuo la precisión por evento quedó en
   0.80–1.00. Probamos volver a 25 % de fondo y no mejoró el F1 por evento.
4. **El vidrio roto corto es el punto débil.** Por ventana aislada el recall de vidrio es 0.94,
   pero en el flujo continuo los golpes de menos de 1.5 s mezclados con fondo se detectan 3 de
   9 veces, contra 13 de 18 para eventos largos. Hay pocos datos (40 clips de vidrio) y un golpe
   de 0.3 s ocupa poco de una ventana de 1 s. Trabajo futuro: ventanas más cortas (0.5 s), más
   datos de vidrio (FSD50K, AudioSet) y *mixup* de eventos sobre fondo durante el
   entrenamiento.
5. **Compuerta de silencio:** evita ejecutar el modelo en el 26 % de las ventanas. En el
   dispositivo eso es ahorro directo de CPU y energía.
6. **Energía (punto extra):** no se midió por falta de hardware. En la Pi se mediría con un
   medidor USB en línea, en reposo y durante la escucha.
