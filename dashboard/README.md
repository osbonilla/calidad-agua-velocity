# ArcGIS Dashboards · "Monitoreo Calidad del Agua"

Tema **Dark**. Encabezado con fondo `#0b3c5d`, texto blanco e icono de gota.

```
┌──────────────┬──────────────────────────────┬─────────────────────────┐
│ ICA promedio │                              │ ICA CCME (últimas 2 h)  │
├──────────────┤            MAPA              ├─────────────────────────┤
│ Críticas     │                              │ Turbiedad + límite 100  │
├──────────────┼───────────────┬──────────────┼─────────────────────────┤
│ Lluvia máx.  │ Lista         │ Detalle      │ OD % sat + mínimo 80 %  │
└──────────────┴───────────────┴──────────────┴─────────────────────────┘
```

## Fuentes
- `calidad_ultimo` → a través del web map (mapa, indicadores, lista, detalle).
- `calidad_historico` → capa independiente (*Select a layer → Browse all layers*) para los tres gráficos.

## Indicadores (capa `calidad_ultimo`)

| Elemento | Data | Advanced formatting |
|---|---|---|
| ICA promedio ahora | Statistic · Average · `ica_inst` | [`arcade/indicador_ica.arcade`](arcade/indicador_ica.arcade) |
| Estaciones críticas | Statistic · Count · filtro `estado_calidad = Crítico` | [`arcade/indicador_estaciones_criticas.arcade`](arcade/indicador_estaciones_criticas.arcade) |
| Lluvia máxima ahora | Statistic · Max · `precipitacion_mm_h` | [`arcade/indicador_lluvia.arcade`](arcade/indicador_lluvia.arcade) |

Los scripts toman el primer valor numérico de `$datapoint`, porque el nombre de la estadística cambia según la versión de Dashboards. Con *Advanced formatting* activo, Dashboards ignora el *Font weight* (no hay negrita).

## Series de tiempo (capa `calidad_historico`)

Configuración común: Categories from *Grouped values* · Category field `timestamp_ms` · Parse dates, resolución *Minute* · Split by `nombre_estacion` · Statistic *Average* · Filtro `timestamp_ms` *is within the last* 2 *hours* · Line / Smoothed line, grosor 2, sin bullets.

| Gráfico | Campo | Value axis | Guides |
|---|---|---|---|
| ICA CCME por estación | `ica_inst` | 0–100 | Bandas *Range* con relleno muy transparente: 0–45 Pobre `#d73027`, 45–65 Marginal `#fc8d59`, 65–80 Regular `#fee08b`, 80–100 Buena `#91cf60` |
| Turbiedad | `turbiedad_ntu` | mín 0, máx automático | *Single* 100, rojo, "Límite T1: 100 UNT" |
| Oxígeno disuelto | `od_saturacion_pct` | 0–100 | *Range* 0–80 rojo suave "Incumple T2" + *Single* 80 verde "Mínimo T2: 80 % sat." |

Colores por estación: DAULE `#4fc3f7`, PICHINCHA `#ba68c8`, COLIMES `#ffb74d`, SANTA LUCIA `#81c784`, DAULE PERIPA `#e57373`. Leyenda solo en el gráfico del ICA (a la derecha); en los otros dos, apagada.

## Lista de estaciones
- Data: `calidad_ultimo`, Sort by `ica_inst` ascendente.
- List → Advanced formatting: [`arcade/lista_estaciones.arcade`](arcade/lista_estaciones.arcade).
- Template:
  ```
  {expression/estacion}     ← negrita
  {expression/linea2}       ← gris #a9b4bf
  ```
- Icon: *Symbol* (toma el color del mapa).

## Detalle (Details)
- Data: `calidad_ultimo`, Maximum features: 1.
- Details: Title y Contents activados; Media y Attachments apagados (usa el pop-up del web map).

## Acciones de la lista (Actions → When selection changes)

| Acción | Destino | Notas |
|---|---|---|
| Filter | Details | Misma capa. Activa *Render only when filtered*. |
| Filter | ICA, Turbiedad y OD (tendencias) | Otra capa: `nombre_estacion` → `nombre_estacion`. Sin *Render only when filtered*. |
| Pan + Flash | Map | Mejor que Zoom: conserva el contexto del río. |

Los indicadores no se filtran: siguen mostrando la red completa.

> **Si el filtro "se pierde" a los segundos:** `calidad_ultimo` reemplaza la entidad de cada estación en cada actualización y el ObjectID cambia. Si pasa, usa un *Category selector* sobre `nombre_estacion` como origen de las acciones (filtra por valor, no por ID).

## Actualización automática
- `calidad_ultimo`: refresh interval del web map (0.1–0.2 min).
- `calidad_historico`: refresh interval de la fuente en el panel **Data** del dashboard (0.5–1 min).

## Reemplazar fuentes (capas recreadas)
Si recreas el feed o el análisis, las capas nuevas tienen otros IDs y los elementos muestran *Data source does not exist or is inaccessible*.
- **Con el panel Data sources** (icono de base de datos en la barra lateral): en cada fuente rota, usa **Configure**. Las que vienen del mapa → **Select a layer → Índice de Calidad del Agua**. La del histórico → **Change → calidad_historico** nuevo. Empareja los campos y guarda. Capturas en el [README principal](../README.md#52-si-recreaste-las-capas-reemplazar-las-fuentes).
- **Sin ese panel:** [`reemplazar_fuentes.py`](reemplazar_fuentes.py) en ArcGIS Notebooks. Primero con `APLICAR = False`; guarda una copia del JSON antes de cambiar.
