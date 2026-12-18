# Web map · "Mapa Calidad Agua SAICA"

Capa: **solo `calidad_ultimo`**. No agregues `calidad_historico` al mapa: al ser una capa con tiempo, Map Viewer activa el control de tiempo y oculta `calidad_ultimo`. El dashboard usa `calidad_historico` directamente desde el contenido.

## Mapa base
Dark Gray Canvas.

## Simbología
Styles → campo `ica_inst_cat` → *Types (unique symbols)*.

| Valor | Color |
|---|---|
| Excelente | `#1a9850` |
| Buena | `#91cf60` |
| Regular | `#fee08b` |
| Marginal | `#fc8d59` |
| Pobre | `#d73027` |
| Otros → "Solo meteorológica" | `#9e9e9e` |

Símbolo de 18 px, sin ajuste automático de tamaño, contorno blanco de 1,5 px y transparencia de contorno 0 %. Agrega "Excelente" con *Add value* aunque aún no tenga registros.

## Etiquetas
`nombre_estacion`, texto blanco, halo negro de 1,5, tamaño 11–12, *Above center*.

## Pop-up
- Título: `{nombre_estacion}`
- Contenido: un único bloque **Arcade** con [`popup_estacion.arcade`](popup_estacion.arcade). Borra el bloque *Fields list*.
- El diseño está pensado para el **tema oscuro** del dashboard (elemento *Details*). En Map Viewer, con fondo blanco, el texto claro se verá poco.

## Propiedades
- Refresh interval: **0.1–0.2 min**.
- Time-based layer visibility: apagado.
- Renombra la capa a **"Índice de Calidad del Agua"** (es el título que aparece en la leyenda).
