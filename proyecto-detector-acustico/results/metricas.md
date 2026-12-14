Medido en: Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 · 2 núcleos · 2026-12-14 00:55
Conjunto de prueba: 1440 ventanas de 1 s (fold 5 de ESC-50)

| Modelo | Archivo (KB) | RAM sesión (MB) | Log-mel (ms) | Modelo (ms) | Total p95 (ms) | Exactitud | Exact. balanceada | F1 macro |
|---|---|---|---|---|---|---|---|---|
| audio_cnn_fp32.onnx | 157.8 | 13.28 | 0.44 | 0.239 | 0.97 | 0.9042 | 0.8758 | 0.7684 |
| audio_cnn_int8.onnx | 54.1 | 13.17 | 0.443 | 0.3 | 0.898 | 0.909 | 0.8756 | 0.7751 |

Coincidencia de predicciones FP32 contra INT8: 0.9924

**audio_cnn_fp32.onnx** por clase:

| Clase | Precisión | Recall | F1 | Soporte |
|---|---|---|---|---|
| fondo | 0.965 | 0.9209 | 0.9424 | 1226 |
| vidrio_roto | 0.381 | 0.9412 | 0.5424 | 17 |
| ladrido | 0.9423 | 0.875 | 0.9074 | 56 |
| alarma | 0.6136 | 0.766 | 0.6814 | 141 |

Matriz de confusión (filas = real, columnas = predicho; orden: fondo, vidrio_roto, ladrido, alarma):

```
 1129     26      3     68
    1     16      0      0
    7      0     49      0
   33      0      0    108
```

**audio_cnn_int8.onnx** por clase:

| Clase | Precisión | Recall | F1 | Soporte |
|---|---|---|---|---|
| fondo | 0.9644 | 0.9274 | 0.9455 | 1226 |
| vidrio_roto | 0.4103 | 0.9412 | 0.5714 | 17 |
| ladrido | 0.9074 | 0.875 | 0.8909 | 56 |
| alarma | 0.6369 | 0.7589 | 0.6926 | 141 |

Matriz de confusión (filas = real, columnas = predicho; orden: fondo, vidrio_roto, ladrido, alarma):

```
 1137     23      5     61
    1     16      0      0
    7      0     49      0
   34      0      0    107
```
