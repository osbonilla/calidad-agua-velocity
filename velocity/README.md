# ArcGIS Velocity: feed, análisis y salidas

Referencia rápida. La guía con capturas y la explicación de cada expresión está en el [README principal](../README.md#paso-2--feed-http-simulator).

Feed: **"Calidad de Agua"**.

## 1. Feed · HTTP Simulator

| Opción | Valor |
|---|---|
| URL or file path | `https://raw.githubusercontent.com/osbonilla/calidad-agua-velocity/main/data/agua.csv` |
| Field separator | `,` |
| Features per execution | `7` (una fila por estación en cada instante) |
| Interval for sending events | `10000` ms (para una demo acelerada: `1000`–`2000`) |
| Repeat simulation | Sí |
| Time field index | `4` (`timestamp_ms`, contando desde 0) |
| Convert to current time | Sí |

**Confirm schema:** la primera fila es el encabezado.

**Key fields:**
- Geometría: X = `longitud`, Y = `latitud`, GCS WGS 1984 (4326)
- Start time: `timestamp_ms`, formato *Epoch milliseconds* (no uses `fecha_hora_utc`: conserva la fecha original)
- Track ID: `id_estacion`

**Al guardar:** no publiques la capa de observaciones del feed (*Also publish a feature layer…* apagado); el histórico lo guarda el análisis.

> Alternativa sin simulador: HTTP Poller contra `data/latest.csv`, regenerado cada 5 min (`simulador/generar_simulacion.py --ultimos 300`). raw.githubusercontent.com cachea ~5 min, por eso el simulador es más fiel a 10 s.

## 2. Análisis en tiempo real · "Monitoreo Calidad de Agua Ecuador"

```
Feed → [1] Datos válidos → [2] Indicadores → [3] Norma AM-097-A → [4] Conteos ICA → [5] ICA instantáneo
                                                                                     ├──► calidad_ultimo
                                                                                     └──► calidad_historico
```

| # | Herramienta | Campos que crea | Archivos |
|---|---|---|---|
| 1 | Filter by Expression | — | `01_datos_validos__filtro.arcade` |
| 2 | Calculate Field | `od_saturacion_pct` (Float64), `turb_var_pct` (Float64), `estado_trofico` (String), `categoria_lluvia` (String) | `02_indicadores__*.arcade` |
| 3 | Calculate Field | `estado_calidad`, `detalle_incumplimientos` (String); `exc_ph`, `exc_od`, `exc_turb`, `exc_ce`, `exc_chl` (Float64) | `03_norma__*.arcade` |
| 4 | Calculate Field | `n_pruebas`, `n_fallas` (Int32), `suma_exc` (Float64) | `04_conteos__*.arcade` |
| 5 | Calculate Field | `ica_inst` (Float64), `ica_inst_cat` (String) | `05_ica__*.arcade` |

### Por qué son 5 nodos separados
- Un campo creado en un *Calculate Field* **no puede usarse dentro del mismo nodo**: cada nodo depende de los campos del anterior.
- El Arcade de Velocity **no admite funciones de arreglos** (`Push`, `Splice`, …) ni guardar `$feature` en una variable: por eso las expresiones usan contadores y concatenación de texto.

## 3. Salidas (Feature layer new)

| Salida | Método de almacenamiento | Al iniciar el análisis | Retención | Uso |
|---|---|---|---|---|
| `calidad_ultimo` | Keep only latest feature for each Track ID | Replace existing features and schema | — | Mapa, indicadores, lista, detalle |
| `calidad_historico` | Add all new features | Keep existing features and schema | 1 mes | Tendencias e informes |

En ArcGIS Enterprise, *Store data in spatiotemporal feature layer* requiere un spatiotemporal big data store registrado. Si no existe, apágalo en ambas salidas.

## 4. Licencia

Cada feed y cada análisis en ejecución ocupa un elemento de la licencia (Standard: 10 en total). Esta demo usa **2**. Toda la lógica está en un solo análisis para no gastar más.
