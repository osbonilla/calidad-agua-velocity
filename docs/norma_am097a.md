# Límites aplicados · Acuerdo Ministerial 097-A (Ecuador)

Fuente: Acuerdo Ministerial 097-A, Anexo 1 del Libro VI del TULSMA, *Norma de calidad ambiental y de descarga de efluentes: recurso agua* ([FAOLEX](https://faolex.fao.org/docs/pdf/ecu155128.pdf)). Verifica con el equipo legal o ambiental que siga siendo la referencia vigente para tu proyecto.

| Parámetro | Criterio | Tabla / uso | Peso en la demo |
|---|---|---|---|
| pH | 6 – 9 | Tabla 1 · fuentes para consumo humano | **Crítico** |
| Turbiedad | ≤ 100 UNT | Tabla 1 · fuentes para consumo humano | **Crítico** |
| Oxígeno disuelto | ≥ 3 mg/L | Tabla 3 · riego agrícola | **Crítico** |
| Oxígeno disuelto | > 80 % de saturación | Tabla 2 · vida acuática, agua dulce | Alerta |
| pH | 6,5 – 9 | Tabla 2 · vida acuática, agua dulce | Alerta |
| Conductividad | ≤ 0,7 mS/cm sin restricción (0,7–3 moderada, > 3 severa) | Tabla 4 · riego | Alerta |

Otros criterios usados:
- **Turbiedad para vida acuática:** la norma la regula contra la condición natural (+5 % si está entre 0 y 50 UTN, +10 % entre 50 y 100, +20 % sobre 100). Se calcula como informativo (`turb_var_pct`), con la mediana real de cada estación como base, pero no genera alertas: la regla está pensada para comparar aguas arriba y abajo de una descarga.
- **Temperatura:** solo aparece en la Tabla 9 (descargas: condición natural ± 3 °C). Se muestra como referencia.
- **Clorofila, redox y precipitación:** sin criterio normativo. Se usan umbrales técnicos:
  - Clorofila (estado trófico): < 2,5 oligotrófico · < 8 mesotrófico · < 25 eutrófico · ≥ 25 hipereutrófico (µg/L). El ICA usa ≤ 8 µg/L como objetivo técnico.
  - Lluvia: 0 sin lluvia · < 2,5 ligera · < 7,6 moderada · < 50 fuerte · ≥ 50 muy fuerte (mm/h).

## Estado de cada lectura
- **Crítico:** incumple algún criterio crítico (consumo humano T1 o riego T3).
- **Alerta:** cumple los críticos pero incumple vida acuática (T2) o conductividad (T4).
- **Cumple:** dentro de todos los criterios.
- **Solo meteorológica:** estaciones sin sensores de calidad (LA TOMA, DAUVIN).

Con los datos de la red, casi todas las lecturas quedan al menos en *Alerta*: el oxígeno disuelto real del río Daule está muy por debajo del 80 % de saturación (a ~27 °C equivale a ~6,3 mg/L).
