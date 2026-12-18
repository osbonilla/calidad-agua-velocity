# Informes automáticos · ArcGIS Notebooks

`Informe_calidad_agua.ipynb` consulta `calidad_historico`, calcula por estación el **ICA CCME del periodo**, el **% del tiempo en cumplimiento** de cada tabla del AM 097-A, los **eventos críticos** (lecturas "Crítico" agrupadas; huecos menores a 5 min no cortan el evento), las estadísticas y la **lluvia acumulada**, y genera un PDF de 4 páginas:

1. Resumen: KPIs, hallazgos automáticos y tabla de cumplimiento (verde ≥ 95 %, amarillo 50–95 %, rojo < 50 %).
2. ICA CCME y turbiedad (bandas de categoría, límite de 100 UNT).
3. Oxígeno disuelto (mínimo de 80 %) y precipitación apilada por estación.
4. Estadísticas mín / prom / máx por parámetro.

Ejemplo: [`../docs/ejemplo_informe_diario.pdf`](../docs/ejemplo_informe_diario.pdf). `informe_core.py` contiene la misma lógica de cálculo, gráficos y PDF, por si quieres usarla fuera de ArcGIS Notebooks.

## Instalación
1. Portal → **Content → New item → Your device** → `Informe_calidad_agua.ipynb` (tipo Notebook). Runtime **Standard** 3.0 o superior.
2. En la celda 1, pega el ID de `calidad_historico` en `ITEM_ID_HISTORICO`.
3. **Kernel → Restart Kernel and Run All Cells.** Usa siempre *Restart*: `MODO_PERIODO` se lee con `globals().get(...)` para aceptar los parámetros de las tareas, y conserva el valor anterior si no reinicias el kernel.
4. Guarda el notebook con un título (así se habilita **Tasks**).

## Periodos (`MODO_PERIODO`)

| Valor | Periodo |
|---|---|
| `dia_anterior` | 00:00–23:59 del día previo, hora Ecuador |
| `semana_anterior` | lunes 00:00 a domingo 23:59 de la semana previa |
| `ultimas_24h` / `ultimos_7d` | ventana móvil hasta ahora |
| `todo_el_historico` | todo lo que tenga la capa (ideal para demos) |

## Correo (opcional)
Cuenta Gmail con verificación en 2 pasos y una **contraseña de aplicación** (Cuenta de Google → Seguridad → Contraseñas de aplicaciones). Para no dejar la contraseña en el notebook, ejecuta **una vez** esta celda y luego bórrala:

```python
import json
json.dump({"usuario": "tu_cuenta@gmail.com",
           "clave":   "xxxx xxxx xxxx xxxx"},          # contraseña de aplicación
          open("/arcgis/home/.correo_saica.json", "w"))
```

En la celda 1 pon los `DESTINATARIOS` y `ENVIAR_CORREO = True` (o pásalo como parámetro de la tarea). Para comprobar que el Notebook Server puede salir al SMTP:

```python
import socket
socket.create_connection(("smtp.gmail.com", 587), timeout=10).close(); print("OK")
```

Si el servidor bloquea la salida, el PDF igual se sube al portal (carpeta *Informes calidad agua*).

## Tareas programadas
**Tasks → Create task** (requiere el privilegio *Schedule notebooks*).

| Tarea | Parámetros | Repetición | Opciones |
|---|---|---|---|
| Informe diario | `MODO_PERIODO = dia_anterior` · `ENVIAR_CORREO = False` | Diaria, 00:10 | Use workspace ✔ · máx. 30 min |
| Informe semanal | `MODO_PERIODO = semana_anterior` · `ENVIAR_CORREO = True` | Semanal, lunes 00:30 | Use workspace ✔ · máx. 60 min |
| Prueba (demo) | `MODO_PERIODO = todo_el_historico` · `ENVIAR_CORREO = True` | Una vez, en 5 min | Use workspace ✔ |

*Use workspace* es necesario porque el notebook guarda los PDF y lee las credenciales en `/arcgis/home`. Deja *Update notebook on completion* apagado. Revisa las ejecuciones en **Notebooks → Manage → Manage tasks**; una tarea se detiene tras 5 fallos seguidos.
