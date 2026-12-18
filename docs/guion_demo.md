# Guion de la demo

## Antes de presentar (10 min)
1. Velocity → **Feeds** → "Calidad de Agua" → **Start**.
2. Velocity → **Analytics** → "Monitoreo Calidad de Agua Ecuador" → **Start**. Revisa *Logs*: sin errores.
3. Espera 3–5 min y abre el dashboard. Deben verse 7 estaciones y las tendencias con datos.
4. Opcional: crea una tarea de notebook *Once* en 5 min con `MODO_PERIODO = todo_el_historico` para mostrar el informe que llega por correo.

> Cada feed y cada análisis encendido ocupa un elemento de licencia. Si aparece "número máximo de feeds y análisis", detén lo que no uses.

## Presentación (8–10 min)

| Momento | Qué mostrar | Mensaje |
|---|---|---|
| 1 · El problema | Mapa con las estaciones de colores | "El río no espera al muestreo mensual: la calidad cambia en horas, sobre todo cuando llueve." |
| 2 · Tiempo real | El ICA promedio y las críticas cambian solos | "Cada 10 segundos llegan 7 lecturas. Velocity las evalúa contra la norma ecuatoriana antes de que lleguen al tablero." |
| 3 · La norma | Lista + Detalle de una estación crítica | "No solo vemos un número: sabemos qué parámetro incumple, contra qué tabla del AM 097-A y por cuánto." |
| 4 · Tendencias | Seleccionar una estación en la lista: los 3 gráficos se filtran | "Turbiedad sobre 100 UNT afecta la captación de agua potable; el oxígeno bajo el 80 % afecta la vida acuática." |
| 5 · El motor | Captura del análisis de Velocity | "Sin código de servidor: 5 nodos y expresiones Arcade. Se replica para cualquier red de sensores." |
| 6 · Informes | PDF en el correo / en el portal | "Cada mañana y cada lunes, el informe llega solo, con hallazgos escritos y el % de cumplimiento por estación." |

## Al terminar
Detén el feed y el análisis para liberar licencia. Con los dos apagados, el informe diario siguiente dirá "No hay datos en el periodo".
