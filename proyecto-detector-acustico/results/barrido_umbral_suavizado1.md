Escenario: `data/escenario_val.wav` · suavizado: 1 ventana(s)

| Umbral | Aciertos | Eventos reales | Falsas alarmas | Duplicados | Precisión | Recall | F1 |
|---|---|---|---|---|---|---|---|
| 0.4 | 15 | 27 | 0 | 1 | 1.0 | 0.556 | 0.714 |
| 0.5 | 15 | 27 | 0 | 0 | 1.0 | 0.556 | 0.714 |
| 0.6 | 14 | 27 | 0 | 0 | 1.0 | 0.519 | 0.683 |
| 0.7 | 12 | 27 | 0 | 0 | 1.0 | 0.444 | 0.615 |
| 0.8 | 9 | 27 | 0 | 0 | 1.0 | 0.333 | 0.5 |

Umbral elegido: 0.5 (mayor F1 por evento; en empate, menos duplicados y umbral más alto)
