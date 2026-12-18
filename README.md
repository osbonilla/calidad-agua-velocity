# ¿Y si tu río te avisara antes de que sea tarde?
### Calidad del agua y sostenibilidad en tiempo real con ArcGIS Velocity

Demo de punta a punta de **monitoreo de la calidad del agua en tiempo real**:

- **Sensores:** reportan cada 10 segundos.
- **Análisis en ArcGIS Velocity:** evalúa cada lectura contra la **norma ambiental del Ecuador (AM 097-A)** y calcula el **Índice de Calidad del Agua (ICA CCME)**.
- **Dashboard operativo:** se actualiza solo.
- **Informes PDF diarios y semanales:** se generan y se envían por correo sin intervención.

**Caso de uso:** la **Red SAICA del río Daule** (Guayas / Manabí, Ecuador), con 5 estaciones de calidad de agua y 2 pluviómetros. Una de las estaciones de calidad es la captación de agua potable de La Toma.

![Dashboard](docs/img/dashboard.png)

> Los datos son **simulados** a partir de los rangos estadísticos reales de la red (ago–oct 2026). La precipitación es totalmente simulada. Ver [Fuentes de datos](#fuentes-de-datos).

**Contenido**
1. [Qué muestra la demo](#qué-muestra-la-demo)
2. [Arquitectura](#arquitectura) · [Stack](#stack-tecnológico) · [Estructura del repositorio](#estructura-del-repositorio)
3. [Consideraciones de arquitectura: consumir la API real](#consideraciones-de-arquitectura-consumir-la-api-real) · [Por qué la API actual no se integra](#por-qué-la-api-actual-no-se-puede-integrar) · [Cambios del proveedor](#cambios-que-debe-hacer-el-proveedor-obligatorios) · [Sin Velocity](#patrón-a--sin-velocity-directo-a-map-viewer) · [Con Velocity](#patrón-b--con-arcgis-velocity) · [Comparación](#comparación) · [HTTPS y seguridad](#https-y-seguridad)
4. **Guía paso a paso:** [0 · Requisitos](#paso-0--requisitos) · [1 · Datos](#paso-1--datos-en-github) · [2 · Feed](#paso-2--feed-http-simulator) · [3 · Análisis](#paso-3--análisis-en-tiempo-real) · [4 · Mapa](#paso-4--mapa-web) · [5 · Dashboard](#paso-5--dashboard) · [6 · Informes](#paso-6--informes-automáticos-notebook) · [7 · Encender y apagar](#paso-7--encender-y-apagar-la-demo)
5. [Problemas frecuentes](#problemas-frecuentes)
6. [Esquema del CSV](#esquema-del-csv) · [Fuentes de datos](#fuentes-de-datos) · [Licencia](#licencia)

> **Cómo leer las capturas:** los recuadros rojos numerados marcan lo que hay que editar. Cada número corresponde a una fila de la tabla que acompaña a la captura.

---

## Qué muestra la demo

| Pregunta del negocio | Cómo la responde la demo |
|---|---|
| ¿Cómo está el agua **ahora mismo**? | Un mapa en vivo colorea cada estación por su ICA. Arriba, los indicadores resumen la red. |
| ¿Se está **cumpliendo la norma**? | Cada lectura se compara con las Tablas 1–4 del AM 097-A. Queda como *Cumple*, *Alerta* o *Crítico*, con el detalle del parámetro que falla. |
| ¿Qué pasa cuando **llueve**? | Las tendencias de turbiedad y OD muestran las líneas de la norma. La lluvia simulada provoca picos de turbiedad. |
| ¿Qué estación preocupa más? | La lista ordena las estaciones por ICA. La ficha de detalle compara cada parámetro con su límite en barras. |
| ¿Cómo informo a la dirección? | Un notebook programado genera un **PDF diario y otro semanal**, los sube al portal y los envía por correo. |

---

## Arquitectura

![Arquitectura de la demo](docs/arquitectura/arquitectura_demo.png)

<details>
<summary>Versión en texto (Mermaid)</summary>

```mermaid
flowchart LR
    subgraph Fuente["Fuente de datos"]
        GH["GitHub<br/>data/agua.csv<br/>(1 día, 7 estaciones,<br/>cada 10 s)"]
    end

    subgraph Velocity["ArcGIS Velocity"]
        FEED["Feed 'Calidad de Agua'<br/>HTTP Simulator<br/>7 registros / 10 s<br/>hora convertida a 'ahora'"]
        subgraph RT["Análisis 'Monitoreo Calidad de Agua Ecuador'"]
            N1["1 · Datos válidos<br/>(filtro)"] --> N2["2 · Indicadores<br/>OD % sat, trófico, lluvia"]
            N2 --> N3["3 · Norma AM 097-A<br/>estado + excursiones"]
            N3 --> N4["4 · Conteos ICA"]
            N4 --> N5["5 · ICA instantáneo<br/>(CCME)"]
        end
        FEED --> N1
    end

    subgraph Portal["ArcGIS Enterprise / Online"]
        ULT[("calidad_ultimo<br/>última lectura<br/>por estación")]
        HIS[("calidad_historico<br/>todas las lecturas<br/>retención 1 mes")]
        MAP["Web map<br/>'Mapa Calidad Agua SAICA'<br/>pop-up Arcade/HTML"]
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
</details>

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

---

## Estructura del repositorio

```
calidad-agua-velocity/
├── data/
│   ├── agua.csv                 # 1 día simulado (60 480 filas, 7 estaciones × 8 640 lecturas), para Velocity
│   └── estaciones.csv           # código, nombre y coordenadas WGS84
├── simulador/
│   └── generar_simulacion.py    # genera agua.csv (o latest.csv para HTTP Poller)
├── velocity/
│   ├── README.md                # referencia rápida del feed, el análisis y las salidas
│   └── arcade/                  # una expresión por campo, en el orden de los nodos
├── mapa/
│   ├── README.md                # simbología, etiquetas, refresco
│   └── popup_estacion.arcade    # pop-up Arcade/HTML con barras contra la norma
├── dashboard/
│   ├── README.md                # elementos, fuentes y acciones
│   ├── arcade/                  # indicadores y lista (advanced formatting)
│   └── reemplazar_fuentes.py    # cambia las fuentes del dashboard por script (versiones sin panel Data sources)
├── notebook/
│   ├── README.md                # instalación, correo y tareas programadas
│   ├── Informe_calidad_agua.ipynb
│   └── informe_core.py
└── docs/
    ├── norma_am097a.md          # límites aplicados y su origen
    ├── indice_ccme.md           # método del ICA instantáneo y del periodo
    ├── guion_demo.md            # cómo presentar la demo
    ├── ejemplo_informe_diario.pdf
    ├── arquitectura/            # diagramas draw.io (.drawio editable + .png)
    └── img/guia/                # capturas señalizadas de esta guía
```

---

## Consideraciones de arquitectura: consumir la API real

En la demo, la fuente es un **CSV simulado** en GitHub, que Velocity reproduce con el *HTTP Simulator*. En producción, las lecturas vienen de la **API de telemetría del proveedor de la red**. Esta sección explica por qué esa API, tal como está hoy, no se puede integrar, qué debe cambiar el proveedor y cómo se consumiría después: **sin Velocity** (directo en Map Viewer) o **con Velocity**.

> [!IMPORTANT]
> **El proveedor debe cambiar la estructura de su API.** Con la estructura actual no se puede integrar ni en Map Viewer ni en Velocity. La transformación (formato, estaciones, coordenadas, parámetros en columnas) se hace **en origen, en la API del proveedor**. No se plantean procesos intermedios (scripts, funciones ni notebooks programados) para adaptarla: duplicarían la lógica, agregarían un punto de falla y dejarían el mantenimiento del lado del consumidor.

Los diagramas usan los iconos oficiales de ArcGIS ([Calcite UI Icons](https://developers.arcgis.com/calcite-design-system/icons/)). Los originales editables están en [`docs/arquitectura/`](docs/arquitectura/) (`.drawio`): ábrelos en [diagrams.net](https://app.diagrams.net) o en draw.io Desktop y exporta de nuevo el PNG si los cambias.

![API actual frente a la API requerida](docs/arquitectura/api_actual_vs_requerida.png)

### Por qué la API actual no se puede integrar

| Estructura actual | Problema para ArcGIS |
|---|---|
| **Login en dos pasos:** `POST` con usuario y clave en el cuerpo JSON, que devuelve un token que **vence a los 15 minutos**. Las consultas envían ese token en la cabecera `Authorization: Bearer`. | Map Viewer no puede hacer un login previo ni enviar cabeceras. El token cambia cada 15 minutos, así que ninguna URL fija sirve. |
| **`data` es un objeto con claves dinámicas**: cada clave es un `timeseries_id` (`"96199": [...]`, `"89238": [...]`). | Ni Map Viewer ni Velocity pueden leer un objeto de claves variables como un listado de entidades. |
| **Formato largo:** cada registro tiene **un solo valor** (`measure_value`) y solo se identifica por `timeseries_id`. | No dice a qué estación ni a qué parámetro pertenece el valor. El análisis necesita **una fila por estación y fecha**, con turbiedad, pH, OD… en columnas. |
| **Sin estación ni coordenadas.** | Sin `latitud` y `longitud` no hay geometría: no se puede dibujar en el mapa. |
| **Límite de 60 peticiones por hora** por cuenta, sumando login y consultas. | Map Viewer consulta la API **desde el navegador de cada usuario** y en cada refresco: pocos usuarios agotan el límite. Consultar serie por serie tampoco es posible (22 series cada 5 minutos son 264 peticiones por hora). |
| **Solo se puede filtrar por una serie a la vez** (`timeseries_id`). | Para tener todas las estaciones hay que pedir todo y separar del lado del consumidor. |

### Cambios que debe hacer el proveedor (obligatorios)

1. **Un endpoint de exportación** que devuelva **GeoJSON** (`application/geo+json`) y **CSV** (`text/csv`), por **HTTPS** (TLS 1.2 o superior) con un certificado válido.
2. **Token de acceso como parámetro de la URL** (`?token=`): una **clave de lectura** de larga duración, distinta del usuario y la clave de login, que no vence cada 15 minutos. Es lo que permite pegar la URL en Map Viewer o en Velocity. Ver las [condiciones de seguridad](#https-y-seguridad).
3. **Una entidad por estación y fecha**, con los parámetros en columnas: `id_estacion`, `nombre_estacion`, coordenadas WGS84, `timestamp_ms` (epoch ms UTC), los parámetros y `calidad_dato`. En el **CSV**, las coordenadas deben llamarse `latitude` y `longitude`: Map Viewer solo detecta nombres como `latitude`/`longitude`, `lat`/`lon` o `y`/`x`, y con `latitud`/`longitud` muestra *Unable to identify latitude and longitude fields*. Ver los [ejemplos de estructura](#ejemplos-de-estructura).
4. **Dos vistas del mismo endpoint:**
   - **Estado actual:** la última lectura de cada estación. Es la que se usa en Map Viewer.
   - **Lecturas nuevas** (`?desde=<epoch_ms>` o `?periodo_minutos=5`): solo las lecturas desde la última consulta, para que no se repitan. Es la que se usa en Velocity.
5. **Respuesta en caché del lado del proveedor**, regenerada cada 5 minutos (la frecuencia de los sensores). Así las consultas de los mapas y de Velocity no consumen el límite de 60 por hora.
6. **CORS** habilitado para el dominio del portal (`Access-Control-Allow-Origin`). Es necesario para que Map Viewer lo lea desde el navegador.
7. **Endpoint versionado** (`/v1/`) y aviso previo antes de cambiar nombres o tipos de campos.

**URLs de ejemplo** (los nombres son ilustrativos):

```
https://<api-del-proveedor>/telemetry/v1/export/estaciones.geojson?token=<clave_lectura>
https://<api-del-proveedor>/telemetry/v1/export/estaciones.csv?token=<clave_lectura>&periodo_minutos=5
```

**Respuesta GeoJSON esperada** (una entidad por estación):

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [-79.751, -0.924] },
      "properties": {
        "id_estacion": "SAICA-020", "nombre_estacion": "DAULE",
        "timestamp_ms": 1796256000000, "fecha_hora_utc": "2026-12-03T00:00:00Z",
        "turbiedad_ntu": 34.03, "conductividad_ms_cm": 0.092, "ph": 7.1,
        "potencial_redox_mv": 724.2, "temperatura_agua_c": null,
        "oxigeno_disuelto_mg_l": 3.96, "clorofila_ug_l": 1.26,
        "precipitacion_mm_h": 0.0, "calidad_dato": "Good"
      }
    }
  ]
}
```

**CSV esperado:** una fila por estación, con estas columnas:

```
id_estacion,nombre_estacion,latitude,longitude,timestamp_ms,fecha_hora_utc,turbiedad_ntu,conductividad_ms_cm,ph,potencial_redox_mv,temperatura_agua_c,oxigeno_disuelto_mg_l,clorofila_ug_l,precipitacion_mm_h,calidad_dato
```

#### Ejemplos de estructura
Estos enlaces muestran **la forma de los datos** que debe devolver el servicio. **No indican cómo debe ser la URL**: el proveedor la define en su plataforma (con su dominio, su ruta y el `?token=` de lectura). Los dos se pueden pegar tal cual en Map Viewer, en *Add layer → Add layer from URL*.

| Formato | Ejemplo | Qué muestra |
|---|---|---|
| **CSV** | https://raw.githubusercontent.com/osbonilla/ejemplo-datos/main/datos.csv | Datos simulados de la demo: **una fila por estación** (su última lectura), con `latitude` y `longitude`, `timestamp_ms` y los parámetros en columnas, con los mismos nombres y unidades que usa el tablero. |
| **GeoJSON** | https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson | Feed público de sismos del USGS: un **FeatureCollection** con un punto por evento, los atributos como propiedades y el tiempo en epoch ms (`time`). Es HTTPS, tiene CORS, no exige login y se actualiza cada minuto. |

Con ese endpoint, pasar de la demo a producción solo cambia la **URL del feed**. El análisis, el mapa, el dashboard y los informes quedan iguales.

---

### Patrón A · Sin Velocity, directo a Map Viewer

![Patrón A · sin Velocity](docs/arquitectura/arquitectura_sin_velocity.png)

- **Cómo:** *Add layer → Add layer from URL* con la URL GeoJSON o CSV del **estado actual**, con el token en la URL y un *Refresh interval* de 5 min (la frecuencia de los sensores).
- **Quién llama a la API:** el **navegador de cada usuario**. Por eso el endpoint necesita **CORS**, **HTTPS** y la **caché** del proveedor.
- **Lo que no tiene:**
  - No guarda histórico.
  - No evalúa la norma en el servidor; la simbología y el pop-up con Arcade se calculan en el cliente.
  - No envía alertas.
  - El token queda visible para cualquiera que abra el mapa (ver [seguridad](#https-y-seguridad)).
- **Úsalo para:** mostrar el estado actual de la red sin licencia de Velocity.

> [!TIP]
> Para probar cómo se comporta una capa por URL en Map Viewer, usa los [ejemplos de estructura](#ejemplos-de-estructura): el CSV de la demo y el GeoJSON de sismos del USGS.

---

### Patrón B · Con ArcGIS Velocity

![Patrón B · con Velocity](docs/arquitectura/arquitectura_con_velocity.png)

- **Cómo:** un feed **HTTP Poller** con la URL de las **lecturas nuevas**, consultada cada 5 min, en lugar del *HTTP Simulator* de la demo. El resto del análisis no cambia.
- **Token:** en la URL (`?token=`) o, si el proveedor lo acepta, en una *custom header*. En los dos casos queda guardado en la configuración del feed: no lo ven los usuarios del mapa.
- **Alertas:** webhook o correo cuando `estado_calidad = "Crítico"`, como una salida más del mismo análisis.

Hay tres formas de conectar la fuente a Velocity:

| Variante | Quién inicia | Cuándo usarla | Configuración clave |
|---|---|---|---|
| **B1 · HTTP Poller** (*pull*) | Velocity consulta el endpoint | El proveedor publica el endpoint de exportación. **Es la recomendada para la Red SAICA.** | Intervalo de 5 min, igual a la frecuencia de los sensores (el mínimo de Velocity es 5 s). Formato GeoJSON o *Delimited* (CSV). Token en la URL o en una *custom header*. |
| **B2 · HTTP Receiver** (*push*) | El proveedor envía cada lectura | El proveedor puede hacer POST a un webhook, o su API **no** es accesible desde internet. | Velocity entrega un endpoint HTTPS propio. Activa la autenticación que ofrece el receptor y comparte la URL solo con el emisor. |
| **B3 · MQTT / Kafka** | Los sensores publican en un *broker* | Pasarela IoT con alta frecuencia o muchos sensores. | Conexión cifrada (MQTT sobre TLS, puerto 8883), *topic* por estación y credenciales del *broker*. |

**Qué agrega Velocity frente al patrón A:**
- **Lógica sin servidores propios:** la norma y el ICA se calculan antes de guardar los datos.
- **Estado actual por Track ID** e **histórico con retención** automática.
- **El token no llega al navegador:** los usuarios leen las capas del portal, no la API.
- **Una sola consulta cada 5 min** a la API, sin importar cuántos usuarios abran el mapa.
- **Alertas** como salida del mismo análisis.
- **Logs y métricas** de ingesta.

**Cuánto cuesta:**
- **Licencia:** cada feed y cada análisis encendido ocupa un elemento de la licencia.
- **Volumen:** el tier contratado limita el volumen que puede consumir cada feed.

---

### Comparación

| Criterio | A · Map Viewer directo | B · Velocity |
|---|---|---|
| Requisito previo | **Endpoint GeoJSON/CSV del proveedor** | **Endpoint GeoJSON/CSV del proveedor** |
| Latencia | Refresh del mapa (5 min) | Intervalo del feed (5 min) |
| Histórico | No | **Sí, con retención** |
| Evaluación de la norma e ICA | Solo visual, en el cliente | **Sí, en Arcade antes de guardar** |
| Alertas | No | **Salida nativa (webhook, correo)** |
| Token de la API | **Visible en el navegador** | Guardado en el feed |
| Consultas a la API | Una por usuario y por refresco | **Una cada 5 min** |
| Requisitos del endpoint | HTTPS + CORS + caché | HTTPS + accesible desde internet (o *push*) |
| Licencias | Ninguna adicional | **Velocity** (2 elementos) |

**Recomendación:**
- **Primero:** el proveedor publica el endpoint de exportación. Sin eso, ninguno de los dos patrones es posible.
- **Monitoreo operativo con norma, histórico y alertas:** **B1**, HTTP Poller cada 5 min.
- **Solo una vista del estado actual, sin Velocity:** **A**, con un token de lectura de alcance limitado.
- **En todos los casos:** los informes de `notebook/` funcionan igual, porque leen `calidad_historico`, que llena Velocity.

---

### HTTPS y seguridad

| | Consideración | Detalle |
|---|---|---|
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/lock-24.svg" width="28" alt="lock"> | **Solo HTTPS, TLS 1.2 o superior** | En la API, el portal y los webhooks. Un portal servido por HTTPS bloquea capas HTTP (contenido mixto). |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/certificate-24.svg" width="28" alt="certificate"> | **Certificados válidos** | Emitidos por una CA pública y con el nombre del dominio correcto. Si el navegador muestra *"No es seguro"* en el portal, corrígelo antes de producción: los navegadores, Velocity y las integraciones pueden rechazar certificados autofirmados o vencidos. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/key-24.svg" width="28" alt="key"> | **Token en la URL, con condiciones** | Va en la URL porque Map Viewer no puede enviar cabeceras ni hacer login. Para que sea aceptable:<ul><li>Una **clave dedicada de solo lectura**, distinta del usuario y la clave de login.</li><li>Limitada a las series de la red.</li><li>**Rotable** sin cambiar la URL base.</li><li>El proveedor no la registra en sus logs de acceso.</li></ul>En el patrón A la ve cualquiera que abra el mapa. En el patrón B solo vive en la configuración del feed. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/users-24.svg" width="28" alt="users"> | **Mínimo privilegio** | Las capas del portal se comparten con grupos. Para publicar hacia afuera, usa **vistas** de solo lectura (*hosted feature layer views*), no la capa que escribe Velocity. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/globe-24.svg" width="28" alt="globe"> | **Alcance de red** | El HTTP Poller necesita que el endpoint sea **accesible desde internet**. Si es interno, el proveedor lo publica detrás de un *API gateway* con lista de IP permitidas, o cambia a *push* (B2). |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/browser-24.svg" width="28" alt="browser"> | **CORS** | Solo aplica al patrón A, donde el navegador llama al endpoint. Velocity llama desde el servidor y no lo necesita. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/clock-24.svg" width="28" alt="clock"> | **Frecuencia y límites** | El intervalo de consulta (5 min) coincide con la frecuencia de los sensores. La caché del proveedor evita que los refrescos de los mapas cuenten contra el límite de 60 peticiones por hora. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/refresh-24.svg" width="28" alt="refresh"> | **Duplicados y orden** | Usa `id_estacion` + `timestamp_ms` como clave. `calidad_ultimo` (Track ID) ya conserva solo la última lectura. Para que `calidad_historico` no guarde lecturas repetidas, cada consulta debe traer solo las lecturas nuevas (`?desde=` o una ventana igual al intervalo). La API actual exige un mínimo de 30 minutos, que se solaparía con consultas cada 5. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/exclamation-mark-triangle-24.svg" width="28" alt="exclamation-mark-triangle"> | **Resiliencia** | Si el endpoint cae, el dashboard muestra la última lectura con su hora: deja visible la "Última lectura" para no confundir dato viejo con dato actual. Revisa los **Logs** del feed. Las lecturas sin calidad (`calidad_dato`) se descartan en el análisis. |
| <img src="https://cdn.jsdelivr.net/npm/@esri/calcite-ui-icons@4.6.0/icons/data-check-24.svg" width="28" alt="data-check"> | **Contrato versionado** | Cambios en nombres o tipos de campos rompen el esquema del feed. El proveedor versiona el endpoint (`/v1/`, `/v2/`) y avisa antes de cambiarlo. |

---

# Guía paso a paso

## Paso 0 · Requisitos
- **ArcGIS Velocity:** al menos **2 elementos en ejecución** (1 feed + 1 análisis). Cada feed y cada análisis encendido ocupa un elemento de la licencia; Standard trae 10.
- **ArcGIS Enterprise 11.x u ArcGIS Online:** con Map Viewer y ArcGIS Dashboards.
- **Notebook Server:** con el privilegio *Schedule notebooks* (runtime 3.0 o superior), solo para los informes.
- **GitHub:** una cuenta para alojar el CSV.

## Paso 1 · Datos en GitHub
Publica este repositorio (o solo `data/agua.csv`). La URL *raw* que usa Velocity es:

```
https://raw.githubusercontent.com/<usuario>/<repo>/main/data/agua.csv
```

Ábrela en el navegador: debe mostrar el texto del CSV. Si sale 404, revisa el nombre de la rama (`main`) y la carpeta `data/`.

Para regenerar el CSV con otra fecha o duración:

```bash
python simulador/generar_simulacion.py --salida data/agua.csv
```

---

## Paso 2 · Feed (HTTP Simulator)
El feed lee el CSV y lo reproduce como si 7 sensores enviaran una lectura cada 10 segundos. Con *Convert to current time*, la hora original del archivo se reemplaza por la hora actual.

### 2.1 Crear el feed
![Crear feed](docs/img/guia/01_feeds_crear.png)

| # | Acción |
|---|---|
| 1 | Menú **INPUT → Feeds**. |
| 2 | **+ Create feed**. |

![Tipo de feed](docs/img/guia/02_tipo_feed.png)

| # | Acción |
|---|---|
| 1 | Tarjeta **Web and Messaging → See all**. |

![HTTP Simulator](docs/img/guia/03_http_simulator.png)

| # | Acción |
|---|---|
| 1 | **HTTP Simulator** (*Simulate events from a text file*). No uses *HTTP Poller* ni *HTTP Receiver*. |

### 2.2 Configurar la simulación
![Configurar simulación](docs/img/guia/04_simulador_config.png)

| # | Campo | Valor | Por qué |
|---|---|---|---|
| 1 | URL or file path | `https://raw.githubusercontent.com/<usuario>/<repo>/main/data/agua.csv` | URL *raw* del CSV. |
| 2 | Field separator | `,` | El CSV está separado por comas. |
| 3 | Features per execution | `7` | Una fila por estación en cada instante. |
| 4 | Interval for sending events | `10000` | 10 s entre envíos, igual que los sensores reales. Usa `2000` para una demo acelerada. |
| 5 | Repeat simulation | ✔ | Al terminar el día simulado, vuelve a empezar. |
| 6 | Time field index | `4` | La columna `timestamp_ms` es la quinta; se cuenta desde 0. |
| 7 | Convert to current time | ✔ | Las lecturas llegan con la hora de ahora, no con la del archivo. |
| 8 | **Next** | | |

### 2.3 Confirmar el esquema
![Confirmar esquema](docs/img/guia/05_esquema.png)

| # | Qué revisar |
|---|---|
| 1 | **Has header row** marcado: la primera fila tiene los nombres de los campos. |
| 2 | Tipos de campo: los dos textos iniciales, `fecha_hora_utc` y `calidad_dato` como **String**; coordenadas y medidas como **Float64**. Las celdas vacías (`null`) son normales en los pluviómetros. |
| 3 | `timestamp_ms` como **Int64**. No debe quedar como String. |

### 2.4 Campos clave
![Campos clave](docs/img/guia/06_campos_clave.png)

| # | Opción | Valor |
|---|---|---|
| 1 | Location type | **X/Y fields** → X = `longitud`, Y = `latitud`, GCS WGS 1984 (4326) |
| 2 | Does your data have date fields? | **Yes** → Start time = `timestamp_ms`, formato **Epoch milliseconds**. No uses `fecha_hora_utc`, que conserva la fecha original. |
| 3 | Track ID | `id_estacion` — identifica a cada estación; las salidas lo usan para guardar la última lectura de cada una. |

### 2.5 Guardar
![Guardar feed](docs/img/guia/07_feed_guardar.png)

| # | Opción | Valor |
|---|---|---|
| 1 | Feed title | `Calidad de Agua` |
| 2 | Also publish a feature layer… | **Apagado**. El histórico lo guarda el análisis; con esto encendido se duplicarían los datos. |
| 3 | **Complete** | |

### 2.6 Iniciar y comprobar
![Feed en ejecución](docs/img/guia/08_feed_corriendo.png)

| # | Qué ver |
|---|---|
| 1 | **Running at 0.7 f/s**: 7 lecturas cada 10 s. Si marca 0, revisa la URL. |
| 2 | **Add to new analytic** abre el editor de análisis con este feed ya puesto. |
| 3 | Las estaciones aparecen en Ecuador. A esta escala se ven como un solo punto. |

---

## Paso 3 · Análisis en tiempo real
El análisis recibe cada lectura del feed y le agrega, en 5 nodos, los indicadores, la evaluación contra la norma y el ICA. Después la escribe en dos capas.

### 3.1 Agregar el feed y los nodos
![Feed existente](docs/img/guia/09_feed_existente.png)

| # | Acción |
|---|---|
| 1 | Si entras por **ANALYTICS → Real-Time → Create**, elige **Existing feed → Calidad de Agua**. |

![Agregar nodos](docs/img/guia/10_agregar_nodo.png)

| # | Acción |
|---|---|
| 1 | El feed queda en el lienzo. Su círculo de salida (derecha) se arrastra hacia el siguiente nodo. |
| 2 | **Manage Data** contiene *Filter by Expression* y *Calculate Field*, las dos herramientas que usa la demo. |

![Calculate Field](docs/img/guia/11_calculate_field.png)

| # | Acción |
|---|---|
| 1 | Lápiz ✏️: renombra el nodo (por ejemplo, `Indicadores`). |
| 2 | Lista de campos del nodo. Cada uno tiene nombre, tipo y expresión Arcade. |
| 3 | **Add field calculation → New field**: agrega un campo nuevo. |
| 4 | **Apply**. El ❗ rojo en el nodo desaparece cuando el flujo llega a una salida. |

### 3.2 El flujo completo
![Flujo completo](docs/img/guia/12_flujo_completo.png)

| # | Nodo | Herramienta | Qué hace |
|---|---|---|---|
| 1 | Calidad de Agua | Feed | 7 lecturas cada 10 s. |
| 2 | Datos válidos | Filter by Expression | Descarta las lecturas con falla de comunicación. |
| 3 | Indicadores | Calculate Field | OD en % de saturación, variación de turbiedad, estado trófico, categoría de lluvia. |
| 4 | Norma AM 097-A | Calculate Field | Estado normativo, detalle de incumplimientos y excursión de cada parámetro. |
| 5 | Conteos ICA | Calculate Field | Cuántos parámetros se evaluaron, cuántos fallan y suma de excursiones. |
| 6 | ICA instantáneo | Calculate Field | ICA CCME (0–100) y su categoría. |
| 7 | calidad_historico | Feature Layer (new) | Guarda **todas** las lecturas (tendencias e informes). |
| 8 | calidad_ultimo | Feature Layer (new) | Guarda **la última** lectura de cada estación (mapa, indicadores, lista). |

**¿Por qué 5 nodos y no uno?** Hay dos reglas del Arcade de Velocity que obligan a separarlos:
- **Un campo creado en un *Calculate Field* no se puede usar en el mismo nodo.** Cada nodo usa los campos creados por el anterior: la norma necesita `od_saturacion_pct` (nodo 3), los conteos necesitan las excursiones (nodo 4) y el ICA necesita los conteos (nodo 5).
- **No admite funciones de arreglos** (`Push`, `Splice`…) **ni guardar `$feature` en una variable.** Por eso las expresiones usan contadores y concatenación de texto.

### 3.3 Nodo «Datos válidos» · Filter by Expression
Solo pasan las lecturas con `calidad_dato = "Good"`. Alrededor del 0,2 % llegan como `Comm Failure`, sin valores fiables.

<details>
<summary><b>Expresión del filtro</b> · <a href="velocity/arcade/01_datos_validos__filtro.arcade"><code>01_datos_validos__filtro.arcade</code></a></summary>

```js
$feature.calidad_dato == "Good"
```
</details>


### 3.4 Nodo «Indicadores» · Calculate Field

| Campo | Tipo | Qué calcula |
|---|---|---|
| `od_saturacion_pct` | Float64 | Oxígeno disuelto como **% de saturación**, según la temperatura del agua (ecuación de Benson-Krause simplificada a nivel del mar). La norma de vida acuática (Tabla 2) usa este valor, no los mg/L. DAULE no mide temperatura y se le asigna 27,5 °C. |
| `turb_var_pct` | Float64 | Variación de la turbiedad respecto a la **condición natural** de cada estación (su mediana real de ago–oct 2026). |
| `estado_trofico` | String | Clasificación por clorofila: Oligotrófico (< 2,5), Mesotrófico (< 8), Eutrófico (< 25) o Hipereutrófico. Son umbrales técnicos, no normativos. |
| `categoria_lluvia` | String | Sin lluvia, Ligera (< 2,5 mm/h), Moderada (< 7,6), Fuerte (< 50) o Muy fuerte. |

<details>
<summary><b>od_saturacion_pct</b> · <a href="velocity/arcade/02_indicadores__od_saturacion_pct.arcade"><code>02_indicadores__od_saturacion_pct.arcade</code></a></summary>

```js
var T = $feature.temperatura_agua_c;
var od = $feature.oxigeno_disuelto_mg_l;
if (IsEmpty(od)) { return null; }
if (IsEmpty(T)) { T = 27.5; }
var cs = 14.652 - 0.41022*T + 0.007991*Pow(T,2) - 0.000077774*Pow(T,3);
return Round(od / cs * 100, 1);
```
</details>

<details>
<summary><b>turb_var_pct</b> · <a href="velocity/arcade/02_indicadores__turb_var_pct.arcade"><code>02_indicadores__turb_var_pct.arcade</code></a></summary>

```js
var base = Decode($feature.id_estacion, "SAICA-020",35.0, "SAICA-030",69.1, "SAICA-040",68.1, "SAICA-060",41.0, "SAICA-070",3.1, null);
var t = $feature.turbiedad_ntu;
if (IsEmpty(base) || IsEmpty(t)) { return null; }
return Round((t - base) / base * 100, 1);
```
</details>

<details>
<summary><b>estado_trofico</b> · <a href="velocity/arcade/02_indicadores__estado_trofico.arcade"><code>02_indicadores__estado_trofico.arcade</code></a></summary>

```js
var c = $feature.clorofila_ug_l;
if (IsEmpty(c)) { return null; }
if (c < 2.5) { return "Oligotrófico"; }
if (c < 8) { return "Mesotrófico"; }
if (c < 25) { return "Eutrófico"; }
return "Hipereutrófico";
```
</details>

<details>
<summary><b>categoria_lluvia</b> · <a href="velocity/arcade/02_indicadores__categoria_lluvia.arcade"><code>02_indicadores__categoria_lluvia.arcade</code></a></summary>

```js
var p = $feature.precipitacion_mm_h;
if (IsEmpty(p)) { return null; }
if (p == 0) { return "Sin lluvia"; }
if (p < 2.5) { return "Ligera"; }
if (p < 7.6) { return "Moderada"; }
if (p < 50) { return "Fuerte"; }
return "Muy fuerte";
```
</details>


### 3.5 Nodo «Norma AM 097-A» · Calculate Field
Compara cada lectura con los límites del Acuerdo Ministerial 097-A. Ver [`docs/norma_am097a.md`](docs/norma_am097a.md).

| Límite | Tabla del AM 097-A | Nivel |
|---|---|---|
| pH entre 6 y 9 | T1 · consumo humano | **Crítico** |
| Turbiedad ≤ 100 UNT | T1 · consumo humano | **Crítico** |
| OD ≥ 3 mg/L | T3 · riego | **Crítico** |
| OD > 80 % de saturación | T2 · vida acuática | Alerta |
| pH entre 6,5 y 9 | T2 · vida acuática | Alerta |
| Conductividad ≤ 0,7 mS/cm | T4 · riego | Alerta |

| Campo | Tipo | Qué calcula |
|---|---|---|
| `estado_calidad` | String | **Crítico** si incumple algún límite crítico; **Alerta** si solo incumple los de alerta; **Cumple** si no incumple ninguno. Las estaciones sin sensores de calidad quedan como **Solo meteorológica**. |
| `detalle_incumplimientos` | String | Texto con cada límite incumplido, por ejemplo `OD <3 mg/L (T3); Turbiedad >100 UNT (T1);`. |
| `exc_ph`, `exc_od`, `exc_turb`, `exc_ce`, `exc_chl` | Float64 | **Excursión CCME** de cada parámetro: `0` si cumple, cuánto se aleja del objetivo si no cumple (por ejemplo, turbiedad de 150 → 0,5) y `null` si la estación no tiene ese sensor. |

<details>
<summary><b>estado_calidad</b> · <a href="velocity/arcade/03_norma__estado_calidad.arcade"><code>03_norma__estado_calidad.arcade</code></a></summary>

```js
var crit = 0;
var aler = 0;
if (!IsEmpty($feature.ph) && ($feature.ph < 6 || $feature.ph > 9)) { crit = crit + 1; }
if (!IsEmpty($feature.turbiedad_ntu) && $feature.turbiedad_ntu > 100) { crit = crit + 1; }
if (!IsEmpty($feature.oxigeno_disuelto_mg_l) && $feature.oxigeno_disuelto_mg_l < 3) { crit = crit + 1; }
if (!IsEmpty($feature.od_saturacion_pct) && $feature.od_saturacion_pct <= 80) { aler = aler + 1; }
if (!IsEmpty($feature.ph) && $feature.ph >= 6 && $feature.ph < 6.5) { aler = aler + 1; }
if (!IsEmpty($feature.conductividad_ms_cm) && $feature.conductividad_ms_cm > 0.7) { aler = aler + 1; }
if (IsEmpty($feature.ph) && IsEmpty($feature.turbiedad_ntu) && IsEmpty($feature.oxigeno_disuelto_mg_l)) { return "Solo meteorológica"; }
if (crit > 0) { return "Crítico"; }
if (aler > 0) { return "Alerta"; }
return "Cumple";
```
</details>

<details>
<summary><b>detalle_incumplimientos</b> · <a href="velocity/arcade/03_norma__detalle_incumplimientos.arcade"><code>03_norma__detalle_incumplimientos.arcade</code></a></summary>

```js
var d = "";
if (!IsEmpty($feature.ph) && ($feature.ph < 6 || $feature.ph > 9)) { d = d + "pH fuera de 6-9 (T1); "; }
if (!IsEmpty($feature.turbiedad_ntu) && $feature.turbiedad_ntu > 100) { d = d + "Turbiedad >100 UNT (T1); "; }
if (!IsEmpty($feature.oxigeno_disuelto_mg_l) && $feature.oxigeno_disuelto_mg_l < 3) { d = d + "OD <3 mg/L (T3); "; }
if (!IsEmpty($feature.od_saturacion_pct) && $feature.od_saturacion_pct <= 80) { d = d + "OD <=80% sat (T2); "; }
if (!IsEmpty($feature.ph) && $feature.ph >= 6 && $feature.ph < 6.5) { d = d + "pH <6,5 (T2); "; }
if (!IsEmpty($feature.conductividad_ms_cm) && $feature.conductividad_ms_cm > 0.7) { d = d + "CE >0,7 mS/cm (T4); "; }
return d;
```
</details>

<details>
<summary><b>exc_ph</b> · <a href="velocity/arcade/03_norma__exc_ph.arcade"><code>03_norma__exc_ph.arcade</code></a></summary>

```js
var v = $feature.ph;
if (IsEmpty(v)) { return null; }
if (v < 6.5) { return 6.5 / v - 1; }
if (v > 9) { return v / 9 - 1; }
return 0;
```
</details>

<details>
<summary><b>exc_od</b> · <a href="velocity/arcade/03_norma__exc_od.arcade"><code>03_norma__exc_od.arcade</code></a></summary>

```js
var v = $feature.od_saturacion_pct;
if (IsEmpty(v)) { return null; }
if (v < 80) { return 80 / Max(v, 1) - 1; }
return 0;
```
</details>

<details>
<summary><b>exc_turb</b> · <a href="velocity/arcade/03_norma__exc_turb.arcade"><code>03_norma__exc_turb.arcade</code></a></summary>

```js
var v = $feature.turbiedad_ntu;
if (IsEmpty(v)) { return null; }
return IIf(v > 100, v / 100 - 1, 0);
```
</details>

<details>
<summary><b>exc_ce</b> · <a href="velocity/arcade/03_norma__exc_ce.arcade"><code>03_norma__exc_ce.arcade</code></a></summary>

```js
var v = $feature.conductividad_ms_cm;
if (IsEmpty(v)) { return null; }
return IIf(v > 0.7, v / 0.7 - 1, 0);
```
</details>

<details>
<summary><b>exc_chl</b> · <a href="velocity/arcade/03_norma__exc_chl.arcade"><code>03_norma__exc_chl.arcade</code></a></summary>

```js
var v = $feature.clorofila_ug_l;
if (IsEmpty(v)) { return null; }
return IIf(v > 8, v / 8 - 1, 0);
```
</details>


### 3.6 Nodo «Conteos ICA» · Calculate Field
Prepara las tres piezas que necesita el ICA CCME.

| Campo | Tipo | Qué calcula |
|---|---|---|
| `n_pruebas` | Int32 | Número de parámetros evaluados en la lectura (los `exc_*` que no son `null`). |
| `n_fallas` | Int32 | Número de parámetros que incumplen (`exc_*` > 0). |
| `suma_exc` | Float64 | Suma de las excursiones. |

<details>
<summary><b>n_pruebas</b> · <a href="velocity/arcade/04_conteos__n_pruebas.arcade"><code>04_conteos__n_pruebas.arcade</code></a></summary>

```js
var n = 0;
if (!IsEmpty($feature.exc_ph)) { n = n + 1; }
if (!IsEmpty($feature.exc_od)) { n = n + 1; }
if (!IsEmpty($feature.exc_turb)) { n = n + 1; }
if (!IsEmpty($feature.exc_ce)) { n = n + 1; }
if (!IsEmpty($feature.exc_chl)) { n = n + 1; }
return n;
```
</details>

<details>
<summary><b>n_fallas</b> · <a href="velocity/arcade/04_conteos__n_fallas.arcade"><code>04_conteos__n_fallas.arcade</code></a></summary>

```js
var f = 0;
if (!IsEmpty($feature.exc_ph) && $feature.exc_ph > 0) { f = f + 1; }
if (!IsEmpty($feature.exc_od) && $feature.exc_od > 0) { f = f + 1; }
if (!IsEmpty($feature.exc_turb) && $feature.exc_turb > 0) { f = f + 1; }
if (!IsEmpty($feature.exc_ce) && $feature.exc_ce > 0) { f = f + 1; }
if (!IsEmpty($feature.exc_chl) && $feature.exc_chl > 0) { f = f + 1; }
return f;
```
</details>

<details>
<summary><b>suma_exc</b> · <a href="velocity/arcade/04_conteos__suma_exc.arcade"><code>04_conteos__suma_exc.arcade</code></a></summary>

```js
var s = 0;
if (!IsEmpty($feature.exc_ph)) { s = s + $feature.exc_ph; }
if (!IsEmpty($feature.exc_od)) { s = s + $feature.exc_od; }
if (!IsEmpty($feature.exc_turb)) { s = s + $feature.exc_turb; }
if (!IsEmpty($feature.exc_ce)) { s = s + $feature.exc_ce; }
if (!IsEmpty($feature.exc_chl)) { s = s + $feature.exc_chl; }
return s;
```
</details>


### 3.7 Nodo «ICA instantáneo» · Calculate Field
Aplica el **CCME Water Quality Index** a una sola lectura. Ver [`docs/indice_ccme.md`](docs/indice_ccme.md).

- **F1 (alcance):** % de parámetros que fallan.
- **F2 (frecuencia):** en una sola lectura es igual a F1. En el informe del periodo, el notebook sí calcula la frecuencia real.
- **F3 (amplitud):** cuánto se alejan de los objetivos.
- **ICA** = 100 − √(F1² + F2² + F3²) / 1,732. Exige al menos 3 parámetros evaluados.

| Campo | Tipo | Qué calcula |
|---|---|---|
| `ica_inst` | Float64 | ICA de 0 a 100, con 1 decimal. |
| `ica_inst_cat` | String | Excelente (≥ 95), Buena (≥ 80), Regular (≥ 65), Marginal (≥ 45) o Pobre. Repite el cálculo de `ica_inst` porque no puede leer un campo creado en el mismo nodo. |

<details>
<summary><b>ica_inst</b> · <a href="velocity/arcade/05_ica__ica_inst.arcade"><code>05_ica__ica_inst.arcade</code></a></summary>

```js
var n = $feature.n_pruebas;
if (IsEmpty(n) || n < 3) { return null; }
var F1 = $feature.n_fallas / n * 100;
var F2 = F1;
var nse = $feature.suma_exc / n;
var F3 = nse / (0.01 * nse + 0.01);
return Round(100 - Sqrt(F1*F1 + F2*F2 + F3*F3) / 1.732, 1);
```
</details>

<details>
<summary><b>ica_inst_cat</b> · <a href="velocity/arcade/05_ica__ica_inst_cat.arcade"><code>05_ica__ica_inst_cat.arcade</code></a></summary>

```js
var n = $feature.n_pruebas;
if (IsEmpty(n) || n < 3) { return null; }
var F1 = $feature.n_fallas / n * 100;
var F2 = F1;
var nse = $feature.suma_exc / n;
var F3 = nse / (0.01 * nse + 0.01);
var i = 100 - Sqrt(F1*F1 + F2*F2 + F3*F3) / 1.732;
if (i >= 95) { return "Excelente"; }
if (i >= 80) { return "Buena"; }
if (i >= 65) { return "Regular"; }
if (i >= 45) { return "Marginal"; }
return "Pobre";
```
</details>


### 3.8 Salidas
Las dos salidas son **Outputs → Feature Layer (new)**, conectadas al mismo círculo de salida de *ICA instantáneo*.

![Salida calidad_historico](docs/img/guia/13_salida_historico.png)

| # | Opción | `calidad_historico` | `calidad_ultimo` |
|---|---|---|---|
| 1 | Store data in spatiotemporal feature layer | Encendido si el portal tiene un *spatiotemporal big data store*; si no, apagado | Igual que el histórico |
| 2 | Data storage method | **Add all new features** | **Keep only latest feature for each Track ID value** |
| 3 | Each time the analytic starts | **Keep existing features and schema** | **Replace existing features and schema** |
| 4 | Data retention | **1 month** (solo aparece con spatiotemporal) | — |

![Nombre de la salida](docs/img/guia/14_salida_nombre.png)

| # | Acción |
|---|---|
| 1 | Nombre exacto: `calidad_historico` o `calidad_ultimo`. Si ya existe una capa con ese nombre de una versión anterior, bórrala antes o usa otro nombre. |
| 2 | **Complete**. |

### 3.9 Crear, iniciar y revisar
![Análisis en ejecución](docs/img/guia/15_analitico_corriendo.png)

| # | Qué ver |
|---|---|
| 1 | Nombre del análisis: `Monitoreo Calidad de Agua Ecuador` (puedes editarlo con el lápiz). |
| 2 | Check verde: el análisis está en ejecución. Las líneas punteadas animadas indican que los datos fluyen. |
| 3 | **Start / Stop**. Tarda 1–3 minutos en arrancar. |
| 4 | **Logs**: revisa que no haya errores. |

![Logs](docs/img/guia/16_logs.png)

| # | Qué ver |
|---|---|
| 1 | Solo mensajes **INFO**. Un **ERROR** con *Identifier not recognized* o *Key not found* indica un campo mal escrito o usado en el mismo nodo donde se crea. |

Después ve a **OUTPUT → Layers**: deben aparecer `calidad_ultimo` y `calidad_historico` con datos.

---

## Paso 4 · Mapa web
![Mapa con la capa](docs/img/guia/17_mapa_capa.png)

| # | Acción |
|---|---|
| 1 | Agrega **solo `calidad_ultimo`** y renómbrala **Índice de Calidad del Agua**: es el título que sale en la leyenda. **No agregues `calidad_historico`**: es una capa con tiempo, activa el control deslizante de tiempo y oculta la otra capa. |
| 2 | **Properties → Refresh interval: 0.1 min**. Sin esto, el mapa y el dashboard no se actualizan solos. Apaga también *Time-based visibility* si aparece. |
| 3 | **Styles** (ver 4.1). |
| 4 | **Pop-ups** (ver 4.3). |
| 5 | **Labels** (ver 4.2). |

Mapa base: **Dark Gray Canvas**. Las capas *Red Hidrológica* y *Límite CRG* son contexto opcional.

### 4.1 Simbología por ICA
**Styles → + Field → `ica_inst_cat` → Types (unique symbols) → Style options.**

![Categorías](docs/img/guia/18_estilo_categorias.png)

| # | Acción |
|---|---|
| 1 | **⋯ → Add value**: agrega las categorías que aún no tienen datos (Excelente, Regular, Marginal…). |
| 2 | Clic en cada círculo: color de relleno, **tamaño 18 px** y contorno blanco de 1,5 px. Marca las casillas ☐ para cambiar todas a la vez. |
| 3 | Activa **Other** y renómbralo **Solo meteorológica**: son los pluviómetros, que no tienen ICA. |

![Agregar valor](docs/img/guia/19_agregar_valor.png)

| # | Campo | Valor |
|---|---|---|
| 1 | Value | Exactamente como en los datos: `Excelente`, `Regular`, `Marginal`. |
| 2 | Label | El mismo texto. |
| 3 | **Done** | |

| Categoría | Color |
|---|---|
| Excelente | `#1a9850` |
| Buena | `#91cf60` |
| Regular | `#fee08b` |
| Marginal | `#fc8d59` |
| Pobre | `#d73027` |
| Solo meteorológica (Other) | `#9e9e9e` |

### 4.2 Etiquetas con el código de la estación
**Labels → Enable labels → Add label class → Expression.**

![Expresión de la etiqueta](docs/img/guia/21_etiqueta_codigo.png)

| # | Acción |
|---|---|
| 1 | Nombre de la expresión: `Código estación`. |
| 2 | Expresión (muestra `020`, `030`… en vez de `SAICA-020`): `Replace($feature.id_estacion, "SAICA-", "")` |
| 3 | **Done**. Estilo: texto blanco, tamaño 11, halo negro de 1,5, *Above center*. |

```js
Replace($feature.id_estacion, "SAICA-", "")
```

![Mapa simbolizado](docs/img/guia/20_mapa_simbolizado.png)

| # | Resultado |
|---|---|
| 1 | Capa renombrada a **Índice de Calidad del Agua**. |
| 2 | Estaciones con su color de ICA y su código. Las grises son los pluviómetros. |

### 4.3 Pop-up con barras contra la norma
![Panel de pop-ups](docs/img/guia/22_popup_panel.png)

| # | Acción |
|---|---|
| 1 | **Title**: `{nombre_estacion}` |
| 2 | **Fields list → ⋯ → Delete**. |
| 3 | **+ Add content → Arcade**. |

![Bloque Arcade](docs/img/guia/23_popup_arcade.png)

| # | Acción |
|---|---|
| 1 | El título queda como `{nombre_estacion}`. |
| 2 | **Edit expression**: pega el código, **Run**, **Done** y guarda el mapa con **Save**. |

El pop-up muestra:
- El ICA grande, coloreado por categoría, y el estado normativo.
- Por cada parámetro, una **barra**: verde si cumple, roja si no. Una **marca blanca** señala el límite del AM 097-A.
- Temperatura, redox, lluvia y la hora de la última lectura.

Está diseñado para el **tema oscuro del dashboard** (elemento *Details*). En Map Viewer, sobre fondo blanco, el texto se ve claro.

> **Importante:** la primera línea, `Expects($feature, '*')`, es obligatoria. El código lee los campos con la variable `f`, y Map Viewer solo descarga los campos que encuentra escritos como `$feature.campo`. Sin esa línea y sin *Fields list*, el pop-up sale vacío: todas las estaciones aparecen como "solo precipitación" y sin fecha.

<details>
<summary><b>Pop-up de la estación</b> · <a href="mapa/popup_estacion.arcade"><code>popup_estacion.arcade</code></a></summary>

```js
Expects($feature, '*');
var f = $feature;
var txt = '#f0f0f0'; var gris = '#a9b4bf';
var ok = '#5fd16f'; var mal = '#ff6b5b'; var warn = '#f2c94c';
var vacio = 'rgba(255,255,255,0.10)';

function seg(w, c) {
  return '<td style="width:' + Round(w, 2) + '%;background-color:' + c +
         ';padding:0;height:6px;font-size:1px;line-height:6px;">&nbsp;</td>';
}
var marca = '<td style="width:2px;background-color:#f0f0f0;padding:0;height:10px;font-size:1px;line-height:10px;">&nbsp;</td>';

// barra de 0 a mx, rellena hasta v, con marcas en lo / hi
function barra(v, lo, hi, mx, cumple) {
  var vv = Min(Max(v, 0), mx);
  var pts = [0, mx, vv];
  if (!IsEmpty(lo)) { Push(pts, lo); }
  if (!IsEmpty(hi)) { Push(pts, hi); }
  pts = Sort(Distinct(pts));
  var c = IIf(cumple, ok, mal);
  var out = '<table style="width:100%;table-layout:fixed;border-collapse:collapse;margin:3px 0 9px 0;"><tr>';
  for (var i = 0; i < Count(pts) - 1; i++) {
    var a = pts[i]; var b = pts[i + 1];
    var w = (b - a) / mx * 100;
    if (w <= 0) { continue; }
    out += seg(w, IIf(b <= vv, c, vacio));
    if ((b == lo || b == hi) && b < mx) { out += marca; }
  }
  return out + '</tr></table>';
}

function fila(nombre, norma, v, pat, unidad, lo, hi, mx, cumple) {
  if (IsEmpty(v)) { return ''; }
  var c = IIf(cumple, txt, mal);
  return '<table style="width:100%;border-collapse:collapse;"><tr>' +
    '<td style="padding:0 2px;font-size:12px;color:' + gris + ';">' + nombre +
      ' <span style="font-size:10px;">' + norma + '</span></td>' +
    '<td style="padding:0 2px;text-align:right;font-size:13px;font-weight:600;white-space:nowrap;color:' + c + ';">' +
      Text(v, pat) + ' <span style="font-size:11px;font-weight:400;color:' + gris + ';">' + unidad + '</span></td>' +
    '</tr></table>' + barra(v, lo, hi, mx, cumple);
}

var html = '<div style="color:' + txt + ';">';

if (!IsEmpty(f.ica_inst)) {
  var cat = f.ica_inst_cat;
  var catC = Decode(cat, 'Excelente','#3ecf8e', 'Buena', ok, 'Regular', warn, 'Marginal','#f5994e', 'Pobre', mal, gris);
  var est = f.estado_calidad;
  var estC = Decode(est, 'Cumple', ok, 'Alerta', warn, 'Crítico', mal, gris);

  html += '<div style="margin:0 2px 8px 2px;">' +
    '<span style="font-size:26px;font-weight:600;color:' + catC + ';">' + Text(f.ica_inst, '#0.0') + '</span>' +
    '<span style="font-size:12px;color:' + gris + ';"> ICA · </span>' +
    '<span style="font-size:12px;color:' + catC + ';font-weight:600;">' + cat + '</span>' +
    '<span style="font-size:12px;color:' + gris + ';"> · AM 097-A </span>' +
    '<span style="font-size:12px;color:' + estC + ';font-weight:600;">' + est + '</span></div>';

  var t = f.turbiedad_ntu; var odp = f.od_saturacion_pct; var odm = f.oxigeno_disuelto_mg_l;
  var ph = f.ph; var ce = f.conductividad_ms_cm; var chl = f.clorofila_ug_l;

  html += fila('Turbiedad', '≤ 100', t, '#,##0.0', 'NTU', null, 100, Max(200, DefaultValue(t, 0) * 1.1), t <= 100);
  html += fila('OD', '≥ 80 %', odp, '#0.0', '% sat', 80, null, 100, odp > 80);
  html += fila('OD', '≥ 3', odm, '#0.00', 'mg/L', 3, null, Max(8, DefaultValue(odm, 0) * 1.1), odm >= 3);
  html += fila('pH', '6,5 – 9', ph, '#0.00', '', 6.5, 9, 14, ph >= 6.5 && ph <= 9);
  html += fila('Conductividad', '≤ 0,7', ce, '#0.000', 'mS/cm', null, 0.7, Max(1, DefaultValue(ce, 0) * 1.1), ce <= 0.7);
  html += fila('Clorofila', '≤ 8', chl, '#0.00', 'µg/L', null, 8, Max(16, DefaultValue(chl, 0) * 1.1), chl <= 8);
} else {
  html += '<div style="margin:0 2px 6px 2px;font-size:12px;color:' + gris + ';">Estación meteorológica · solo precipitación</div>';
}

var extra = [];
if (!IsEmpty(f.temperatura_agua_c)) { Push(extra, 'Temp. ' + Text(f.temperatura_agua_c, '#0.0') + ' °C'); }
if (!IsEmpty(f.potencial_redox_mv)) { Push(extra, 'Redox ' + Text(f.potencial_redox_mv, '#,##0') + ' mV'); }
Push(extra, 'Lluvia ' + Text(DefaultValue(f.precipitacion_mm_h, 0), '#0.0') + ' mm/h');
html += '<div style="font-size:12px;color:' + gris + ';margin:0 2px;">' + Concatenate(extra, '  ·  ') + '</div>';

html += '<div style="font-size:10px;color:' + gris + ';margin:6px 2px 0 2px;">Última lectura ' +
        Text(f.timestamp_ms, 'DD/MM/YYYY HH:mm:ss') + '  ·  marca blanca = límite AM 097-A</div></div>';

return { type: 'text', text: html };
```
</details>


---

## Paso 5 · Dashboard
Tema **Dark**, encabezado `#0b3c5d`. La configuración de cada elemento está en [`dashboard/README.md`](dashboard/README.md).

![Dashboard final](docs/img/guia/27_dashboard_final.png)

| # | Elemento | Fuente | Qué muestra |
|---|---|---|---|
| 1 | Indicadores | `calidad_ultimo` (desde el mapa) | ICA promedio de la red, estaciones críticas (de 5) y lluvia máxima. |
| 2 | Mapa | Web map | Estaciones en vivo. La lista lo mueve con *Pan + Flash*. |
| 3 | Lista | `calidad_ultimo` | Estaciones ordenadas por ICA, de peor a mejor. Al seleccionar una, filtra el detalle y los gráficos. |
| 4 | Detalle | `calidad_ultimo` | El pop-up con barras de la estación seleccionada. |
| 5 | Tendencias | `calidad_historico` | ICA, turbiedad (límite 100 UNT) y OD % (mínimo 80 %) de las últimas 2 horas. |

### 5.1 Expresiones del dashboard
Los indicadores usan **Advanced formatting**. Toman el primer valor numérico de `$datapoint`, porque el nombre de la estadística cambia según la versión de Dashboards.

<details>
<summary><b>Indicador · ICA promedio ahora (Average de ica_inst)</b> · <a href="dashboard/arcade/indicador_ica.arcade"><code>indicador_ica.arcade</code></a></summary>

```js
var v = null;
for (var k in $datapoint) {
  if (TypeOf($datapoint[k]) == 'Number') { v = $datapoint[k]; break; }
}
if (IsEmpty(v)) { return { middleText: 'Sin datos', noValue: false }; }

v = Round(v, 1);
var c = When(v < 45, '#d73027', v < 65, '#fc8d59', v < 80, '#fee08b', '#91cf60');
var cat = When(v < 45, 'Pobre', v < 65, 'Marginal', v < 80, 'Regular', v < 95, 'Buena', 'Excelente');

return {
  topText: 'ICA promedio ahora',
  topTextMaxSize: 'medium',
  middleText: Text(v, '#0.0'),
  middleTextColor: c,
  middleTextMaxSize: 'large',
  bottomText: cat + ' · Índice CCME (0-100)',
  bottomTextColor: c,
  bottomTextMaxSize: 'medium',
  noValue: false
}
```
</details>

<details>
<summary><b>Indicador · Estaciones críticas (Count, filtro estado_calidad = Crítico)</b> · <a href="dashboard/arcade/indicador_estaciones_criticas.arcade"><code>indicador_estaciones_criticas.arcade</code></a></summary>

```js
var v = 0;
for (var k in $datapoint) {
  if (TypeOf($datapoint[k]) == 'Number') { v = $datapoint[k]; break; }
}
var c = IIf(v > 0, '#d73027', '#91cf60');

return {
  topText: 'Estaciones críticas',
  topTextMaxSize: 'medium',
  middleText: Text(v) + ' / 5',
  middleTextColor: c,
  middleTextMaxSize: 'large',
  bottomText: IIf(v > 0, 'Incumplen Tabla 1 o 3 (AM 097-A)', 'Sin incumplimientos críticos'),
  bottomTextColor: c,
  bottomTextMaxSize: 'medium',
  noValue: false
}
```
</details>

<details>
<summary><b>Indicador · Lluvia máxima ahora (Max de precipitacion_mm_h)</b> · <a href="dashboard/arcade/indicador_lluvia.arcade"><code>indicador_lluvia.arcade</code></a></summary>

```js
var v = 0;
for (var k in $datapoint) {
  if (TypeOf($datapoint[k]) == 'Number') { v = $datapoint[k]; break; }
}
v = Round(v, 1);
var cat = When(v == 0, 'Sin lluvia', v < 2.5, 'Ligera', v < 7.6, 'Moderada', v < 50, 'Fuerte', 'Muy fuerte');
var c = When(v == 0, '#9e9e9e', v < 2.5, '#9ecae1', v < 7.6, '#4292c6', v < 50, '#2171b5', '#6a51a3');

return {
  topText: 'Lluvia máxima ahora',
  topTextMaxSize: 'medium',
  middleText: Text(v) + ' mm/h',
  middleTextColor: c,
  middleTextMaxSize: 'large',
  bottomText: cat,
  bottomTextColor: c,
  bottomTextMaxSize: 'medium',
  noValue: false
}
```
</details>

<details>
<summary><b>Lista · dos líneas por estación</b> · <a href="dashboard/arcade/lista_estaciones.arcade"><code>lista_estaciones.arcade</code></a></summary>

```js
var ica = $datapoint.ica_inst;
var linea2 = IIf(IsEmpty(ica),
  'Solo meteorológica',
  'ICA ' + Text(ica, '#0.0') + ' · ' + $datapoint.ica_inst_cat + ' · ' + $datapoint.estado_calidad);
return {
  textColor: '',
  backgroundColor: '',
  separatorColor: '',
  selectionColor: '',
  selectionTextColor: '',
  attributes: { estacion: $datapoint.nombre_estacion, linea2: linea2 }
}
```
</details>


### 5.2 Si recreaste las capas: reemplazar las fuentes
Cuando el feed o el análisis se crean de nuevo, las capas tienen IDs nuevos y el dashboard muestra **"Data source does not exist or is inaccessible"**. El mapa sigue funcionando porque es el mismo web map.

![Fuentes rotas](docs/img/guia/24_dashboard_fuentes_rotas.png)

| # | Acción |
|---|---|
| 1 | Botón **Data sources** de la barra lateral (icono de base de datos). |
| 2 | Elementos con la fuente rota. |

**Fuente que viene del mapa** (indicadores, lista, detalle):

![Fuente del mapa](docs/img/guia/25_fuente_mapa.png)

| # | Acción |
|---|---|
| 1 | No toques *Change* (el mapa es el mismo). En **Select a layer**, elige **Índice de Calidad del Agua**. |
| 2 | Empareja cada campo con el de igual nombre. |
| 3 | **Done**. |

**Fuente del histórico** (los 3 gráficos):

![Fuente del histórico](docs/img/guia/26_fuente_historico.png)

| # | Acción |
|---|---|
| 1 | **Change** → elige el item **calidad_historico** nuevo (el más reciente). |
| 2 | Empareja `timestamp_ms`, `nombre_estacion`, `ica_inst`, `turbiedad_ntu` y `od_saturacion_pct`. |
| 3 | **Done** y guarda el dashboard. |

Después revisa que las **acciones de la lista** sigan configuradas:
- **Filter → Details**, con *Render only when filtered*.
- **Filter → gráficos**, emparejando `nombre_estacion` con `nombre_estacion`.
- **Pan + Flash → Map**.

Si tu versión de Dashboards no tiene el panel *Data sources*, usa [`dashboard/reemplazar_fuentes.py`](dashboard/reemplazar_fuentes.py) en un notebook:
1. Ejecútalo primero con `APLICAR = False` para ver qué va a cambiar.
2. Luego ejecútalo con `APLICAR = True`. Guarda una copia del JSON antes de cambiar nada.

---

## Paso 6 · Informes automáticos (Notebook)
Detalle completo en [`notebook/README.md`](notebook/README.md). Ejemplo: [`docs/ejemplo_informe_diario.pdf`](docs/ejemplo_informe_diario.pdf).

1. Sube `notebook/Informe_calidad_agua.ipynb` y `notebook/informe_core.py` al Notebook Server (runtime Standard 3.0+).
2. En la celda de configuración, cambia el **ID de `calidad_historico`**. Está en la URL del item, después de `id=`:
   ```python
   ITEM_ID_HISTORICO = "pega_aquí_el_id"
   ```
3. Para probarlo el mismo día en que creaste la capa, usa `todo_el_historico`. Con `dia_anterior` saldría vacío, porque ayer no había datos:
   ```python
   MODO_PERIODO = globals().get("MODO_PERIODO", "todo_el_historico")
   ```
4. **Kernel → Restart & Run All**. Usa siempre *Restart*: si no, `MODO_PERIODO` conserva el valor anterior.
5. **Correo (opcional):** guarda el usuario y la contraseña de aplicación **una sola vez** en `/arcgis/home/.correo_saica.json`, siguiendo `notebook/README.md`. Nunca los escribas en el notebook ni los subas a GitHub; el `.gitignore` ya excluye ese archivo.
6. Crea las **tareas programadas**. En las dos activa **Use workspace**, que es donde están las credenciales y se guardan los PDF:

| Tarea | Parámetros | Frecuencia |
|---|---|---|
| Informe diario | `MODO_PERIODO = dia_anterior` | Todos los días |
| Informe semanal | `MODO_PERIODO = semana_anterior` · `ENVIAR_CORREO = True` | Lunes |
| Prueba (demo) | `MODO_PERIODO = todo_el_historico` · `ENVIAR_CORREO = True` | Una vez, en 5 min |

---

## Paso 7 · Encender y apagar la demo
**Antes de presentar (unos 10 min):**
1. Velocity → **Feeds → Calidad de Agua → Start**.
2. **Analytics → Monitoreo Calidad de Agua Ecuador → Start**. Revisa *Logs*.
3. Espera 3–5 min y abre el dashboard: deben verse 7 estaciones y tendencias con datos.

**Al terminar:** detén el feed y el análisis para liberar los elementos de la licencia.

El guion de la presentación está en [`docs/guion_demo.md`](docs/guion_demo.md).

---

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| El feed marca 0 f/s | La URL no es la *raw* o la rama no es `main` | Abre la URL en el navegador: debe mostrar el CSV. |
| *Identifier not recognized* en Velocity | Uso de `Push`/`Splice` o de `var f = $feature` | Reescribe la expresión con contadores y `$feature.campo`. |
| *Key not found* en Velocity | El campo se creó en el mismo *Calculate Field* | Muévelo a un nodo posterior o repite el cálculo (como `ica_inst_cat`). |
| *Maximum number of running items* | Licencia sin elementos libres | Detén feeds o análisis que no uses. |
| `calidad_ultimo` desaparece del mapa | `calidad_historico` está en el mismo mapa y activó el control de tiempo | Quita el histórico del mapa; el dashboard lo usa directo. |
| Pop-up vacío, "solo precipitación", sin fecha | Falta `Expects($feature, '*')` y se borró *Fields list* | Agrega esa línea al inicio del Arcade. |
| Dashboard: *Data source does not exist* | Capas recreadas con IDs nuevos | [Paso 5.2](#52-si-recreaste-las-capas-reemplazar-las-fuentes). |
| El filtro de la lista "se pierde" | `calidad_ultimo` cambia el ObjectID en cada actualización | Usa un *Category selector* sobre `nombre_estacion` como origen de las acciones. |
| Notebook: *0 lecturas* | Periodo sin datos (`dia_anterior` el primer día) o kernel sin reiniciar | `todo_el_historico` + *Restart & Run All*. |
| No llega el correo | El Notebook Server no sale al SMTP o la contraseña no es de aplicación | Prueba `socket.create_connection(("smtp.gmail.com", 587))`; el PDF igual se sube al portal. |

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

- **Mediciones:** datos simulados a partir de los rangos (mediana, P5 y P95) de las mediciones reales de la Red SAICA, ago–oct 2026. Solo se usaron lecturas con calidad *Good*.
- **Ubicaciones:** georreferencia de los sensores de la Red SAICA (`data/estaciones.csv`). En la fuente, las coordenadas de DAULE y DAULE PERIPA parecen intercambiadas; se dejaron tal cual.
- **Norma:** Acuerdo Ministerial 097-A, Anexo 1 del Libro VI del TULSMA — Norma de calidad ambiental y de descarga de efluentes: recurso agua. Ver [`docs/norma_am097a.md`](docs/norma_am097a.md).
- **Índice:** CCME Water Quality Index (Canadian Council of Ministers of the Environment). Ver [`docs/indice_ccme.md`](docs/indice_ccme.md).

---

## Licencia

MIT. Ver [LICENSE](LICENSE). Los nombres ArcGIS, ArcGIS Velocity, ArcGIS Dashboards y ArcGIS Notebooks son marcas de Esri.
