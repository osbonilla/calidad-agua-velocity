# ¿Y si tu río te avisara antes de que sea tarde?
### Calidad del agua y sostenibilidad en tiempo real con ArcGIS Velocity

Demo de punta a punta de **monitoreo de la calidad del agua en tiempo real**: sensores IoT que reportan cada 10 segundos, una analítica en **ArcGIS Velocity** que evalúa cada lectura contra la **norma ambiental del Ecuador (AM 097-A)** y calcula un **Índice de Calidad del Agua (ICA CCME)**, un **dashboard operativo** que se actualiza solo e **informes PDF diarios y semanales** que se generan y envían por correo sin intervención humana.

El caso de uso es la **Red SAICA del río Daule** (Guayas / Manabí, Ecuador): 5 estaciones de calidad de agua y 2 pluviómetros, incluida la captación de agua potable de La Toma.

![Dashboard](docs/img/dashboard.png)

> Los datos son **simulados** a partir de los rangos estadísticos reales de la red (ago–oct 2026). La precipitación es totalmente simulada. Ver [Fuentes de datos](#fuentes-de-datos).

---

## Qué muestra la demo

| Pregunta del negocio | Cómo la responde la demo |
|---|---|
| ¿Cómo está el agua **ahora mismo**? | Mapa en vivo con cada estación coloreada por su ICA, más indicadores de la red. |
| ¿Se está **cumpliendo la norma**? | Cada lectura se evalúa contra las Tablas 1–4 del AM 097-A y queda marcada como *Cumple*, *Alerta* o *Crítico*, con el detalle de qué parámetro falla. |
| ¿Qué pasa cuando **llueve**? | Tendencias de turbiedad y OD con las líneas de la norma; la lluvia simulada dispara picos de turbiedad. |
| ¿Qué estación preocupa más? | Lista ordenada por ICA y ficha de detalle con barras contra el límite de cada parámetro. |
| ¿Cómo informo a la dirección? | Un notebook programado genera un **PDF diario y otro semanal**, los sube al portal y los envía por correo. |

---

## Arquitectura

```mermaid
flowchart LR
    subgraph Fuente["Fuente de datos"]
        GH["GitHub<br/>data/agua.csv<br/>(1 día, 7 estaciones,<br/>cada 10 s)"]
    end

    subgraph Velocity["ArcGIS Velocity"]
        FEED["Feed<br/>HTTP Simulator<br/>7 registros / 10 s<br/>hora convertida a 'ahora'"]
        subgraph RT["Análisis en tiempo real"]
            N1["1 · Datos válidos<br/>(filtro)"] --> N2["2 · Indicadores<br/>OD % sat, trófico, lluvia"]
            N2 --> N3["3 · Norma AM 097-A<br/>estado + excursiones"]
            N3 --> N4["4 · Conteos ICA"]
            N4 --> N5["5 · ICA CCME<br/>instantáneo"]
        end
        FEED --> N1
    end

    subgraph Portal["ArcGIS Enterprise / Online"]
        ULT[("calidad_ultimo<br/>última lectura<br/>por estación")]
        HIS[("calidad_historico<br/>todas las lecturas<br/>retención 1 mes")]
        MAP["Web map<br/>pop-up Arcade/HTML"]
        DASH["ArcGIS Dashboards<br/>mapa · indicadores ·<br/>lista · detalle · tendencias"]
        NB["ArcGIS Notebooks<br/>tareas diaria y semanal"]
        PDF["Informe PDF<br/>(elemento del portal)"]
    end

    MAIL["Correo SMTP<br/>(Gmail / O365)"]

    GH --> FEED
    N5 --> ULT
    N5 --> HIS
    ULT --> MAP --> DASH
    HIS --> DASH
    HIS --> NB --> PDF
    NB --> MAIL
```

Flujo del análisis en Velocity:

![Análisis en Velocity](docs/img/velocity_analisis.png)

---

## Stack tecnológico

| Capa | Tecnología | Uso en la demo |
|---|---|---|
| Datos de origen | **GitHub** (raw.githubusercontent.com) | Aloja el CSV de simulación que consume Velocity. |
| Simulación | **Python 3** (solo biblioteca estándar) | `simulador/generar_simulacion.py` genera lecturas realistas: ciclo diario, eventos de lluvia, sesgo de turbiedad y clorofila, fallas de comunicación. |
| Ingesta en tiempo real | **ArcGIS Velocity · HTTP Simulator** | Reproduce el CSV como si fueran sensores en vivo, con la hora actual. |
| Analítica | **ArcGIS Velocity · Real-time analytic + Arcade** | Filtro, indicadores, evaluación normativa, excursiones e ICA CCME por lectura. |
| Almacenamiento | **Capas de entidades** (espaciotemporal o relacional) | `calidad_ultimo` (estado actual) y `calidad_historico` (histórico). |
| Visualización | **Map Viewer** + **ArcGIS Dashboards** | Mapa simbolizado por ICA, pop-up Arcade/HTML con barras, indicadores, lista interactiva, detalle y series de tiempo con guías de la norma. |
| Informes | **ArcGIS Notebooks / Notebook Server** · ArcGIS API for Python · pandas · matplotlib | PDF de 4 páginas, subida al portal, envío por correo, tareas programadas. |
| Notificación | **SMTP** (Gmail con contraseña de aplicación u Office 365) | Envío del informe con resumen HTML y PDF adjunto. |

**Licencias y requisitos:** ArcGIS Velocity con al menos **2 elementos en ejecución** (1 feed + 1 análisis); ArcGIS Enterprise 11.x u ArcGIS Online; Notebook Server con el privilegio *Schedule notebooks* (runtime 3.0 o superior).

---

## Estructura del repositorio

```
calidad-agua-velocity/
├── data/
│   ├── agua.csv                 # 1 día simulado (60 480 filas, 7 estaciones × 8 640 lecturas)
│   └── estaciones.csv           # código, nombre y coordenadas WGS84
├── simulador/
│   └── generar_simulacion.py    # genera agua.csv (o latest.csv para HTTP Poller)
├── velocity/
│   ├── README.md                # configuración del feed, del análisis y de las salidas
│   └── arcade/                  # una expresión por campo, en el orden de los nodos
├── mapa/
│   ├── README.md                # simbología, etiquetas, refresco
│   └── popup_estacion.arcade    # pop-up Arcade/HTML con barras contra la norma
├── dashboard/
│   ├── README.md                # elementos, fuentes y acciones
│   └── arcade/                  # indicadores y lista (advanced formatting)
├── notebook/
│   ├── README.md                # instalación, correo y tareas programadas
│   ├── Informe_calidad_agua.ipynb
│   └── informe_core.py          # misma lógica del notebook, para uso fuera de ArcGIS
└── docs/
    ├── norma_am097a.md          # límites aplicados y su origen
    ├── indice_ccme.md           # método del ICA instantáneo y del periodo
    ├── guion_demo.md            # cómo encender y presentar la demo
    ├── ejemplo_informe_diario.pdf
    └── img/
```

---

## Puesta en marcha (resumen)

1. **Datos.** Publica este repositorio (o solo `data/agua.csv`) en GitHub. URL raw:
   `https://raw.githubusercontent.com/<usuario>/<repo>/main/data/agua.csv`
2. **Feed en Velocity.** HTTP Simulator con esa URL, 7 entidades por ejecución, cada 10 000 ms, campo de tiempo índice 4 (`timestamp_ms`) y *Convert to current time*. Detalle en [`velocity/README.md`](velocity/README.md).
3. **Análisis en Velocity.** Cinco nodos *Filter / Calculate Field* con las expresiones de [`velocity/arcade/`](velocity/arcade) y dos salidas: `calidad_ultimo` y `calidad_historico`.
4. **Mapa.** Web map con `calidad_ultimo`, simbología por `ica_inst_cat` y el pop-up de [`mapa/popup_estacion.arcade`](mapa/popup_estacion.arcade).
5. **Dashboard.** Elementos y acciones según [`dashboard/README.md`](dashboard/README.md).
6. **Informes.** Sube el notebook, pega el ID de `calidad_historico` y crea las tareas diaria y semanal: [`notebook/README.md`](notebook/README.md).

Para presentar la demo ver [`docs/guion_demo.md`](docs/guion_demo.md).

---

## Esquema del CSV

Una fila = una estación en un instante (cada 10 s).

| Campo | Tipo | Descripción |
|---|---|---|
| `id_estacion` | texto | Código SAICA (`SAICA-020`…). **Track ID** en Velocity. |
| `nombre_estacion` | texto | DAULE, SANTA LUCIA, COLIMES, PICHINCHA, DAULE PERIPA, LA TOMA, DAUVIN |
| `latitud`, `longitud` | decimal | WGS84 (EPSG:4326) |
| `timestamp_ms` | entero | Epoch en milisegundos (UTC). **Start time** en Velocity. |
| `fecha_hora_utc` | texto | ISO 8601, solo de referencia |
| `turbiedad_ntu` | decimal | NTU / UNT |
| `conductividad_ms_cm` | decimal | mS/cm |
| `ph` | decimal | unidades de pH |
| `potencial_redox_mv` | decimal | mV |
| `temperatura_agua_c` | decimal | °C (DAULE no tiene sensor: vacío) |
| `oxigeno_disuelto_mg_l` | decimal | mg/L |
| `clorofila_ug_l` | decimal | µg/L |
| `precipitacion_mm_h` | decimal | mm/h (simulado) |
| `calidad_dato` | texto | `Good` o `Comm Failure` (~0,2 %) |

LA TOMA y DAUVIN son **pluviómetros**: solo tienen `precipitacion_mm_h`; los campos de calidad van vacíos.

---

## Fuentes de datos

- **Mediciones:** datos simulados con base en los rangos (mediana, P5 y P95) de las mediciones reales de la Red SAICA, ago–oct 2026, solo lecturas con calidad *Good*.
- **Ubicaciones:** georreferencia de los sensores de la Red SAICA (`data/estaciones.csv`). Las coordenadas de DAULE y DAULE PERIPA parecen intercambiadas en la fuente; se dejaron tal cual.
- **Norma:** Acuerdo Ministerial 097-A, Anexo 1 del Libro VI del TULSMA — Norma de calidad ambiental y de descarga de efluentes: recurso agua. Ver [`docs/norma_am097a.md`](docs/norma_am097a.md).
- **Índice:** CCME Water Quality Index (Canadian Council of Ministers of the Environment). Ver [`docs/indice_ccme.md`](docs/indice_ccme.md).

---

## Licencia

MIT. Ver [LICENSE](LICENSE). Los nombres ArcGIS, ArcGIS Velocity, ArcGIS Dashboards y ArcGIS Notebooks son marcas de Esri.
