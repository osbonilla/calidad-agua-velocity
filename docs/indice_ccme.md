# Índice de Calidad del Agua · CCME WQI

El CCME WQI (Canadian Council of Ministers of the Environment) combina tres factores sobre un conjunto de variables y objetivos:

- **F1 · alcance:** % de variables que incumplen su objetivo al menos una vez.
- **F2 · frecuencia:** % de pruebas individuales que incumplen.
- **F3 · amplitud:** cuánto se exceden, a partir de las excursiones.

```
excursión = valor / objetivo − 1     (objetivo máximo)
excursión = objetivo / valor − 1     (objetivo mínimo)
nse = Σ excursiones / nº de pruebas
F3  = nse / (0,01·nse + 0,01)
ICA = 100 − √(F1² + F2² + F3²) / 1,732
```

| Categoría | ICA |
|---|---|
| Excelente | ≥ 95 |
| Buena | 80 – 94 |
| Regular | 65 – 79 |
| Marginal | 45 – 64 |
| Pobre | < 45 |

## Objetivos usados

| Variable | Objetivo | Origen |
|---|---|---|
| pH | 6,5 – 9 | AM 097-A Tabla 2 |
| Oxígeno disuelto | ≥ 80 % saturación | AM 097-A Tabla 2 |
| Turbiedad | ≤ 100 UNT | AM 097-A Tabla 1 |
| Conductividad | ≤ 0,7 mS/cm | AM 097-A Tabla 4 |
| Clorofila | ≤ 8 µg/L | Objetivo técnico (límite eutrófico) |

Se requieren al menos 3 variables con dato; si no, el ICA queda vacío (pluviómetros).

## Dos versiones del índice

| | ICA instantáneo (Velocity) | ICA del periodo (notebook) |
|---|---|---|
| Dónde | Nodo 5 del análisis en tiempo real | `ccme()` en el notebook |
| Datos | Una lectura | Todas las lecturas del día o la semana |
| F1 / F2 | F2 = F1 (una sola prueba por variable) | Calculados por separado, como en el método original |
| Uso | Mapa, indicadores, lista, tendencias | Informe PDF |

El ICA instantáneo es una **adaptación** para tiempo real: penaliza más que el del periodo porque F1 = F2. El valor oficial del método es el del periodo.
