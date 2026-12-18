# Reemplaza las fuentes de datos de un dashboard después de recrear las capas de Velocity.
# Úsalo en ArcGIS Notebooks si tu versión de Dashboards no tiene el panel "Data sources → Change".
#
# Qué hace:
#   1. Saca una copia de seguridad del JSON del dashboard (en /arcgis/home).
#   2. Cambia el ID del item viejo de calidad_historico por el nuevo.
#   3. Cambia el ID de la capa vieja del web map (calidad_ultimo) por la nueva.
# Con APLICAR = False solo muestra lo que va a cambiar.

import json, re, datetime
from arcgis.gis import GIS

gis = GIS("home")

TITULO_DASHBOARD = "Monitoreo Calidad del Agua"   # título exacto del dashboard
TITULO_MAPA      = "Mapa Calidad Agua SAICA"
TITULO_HISTORICO = "calidad_historico"            # capa nueva creada por Velocity
TITULO_CAPA_MAPA = "Índice de Calidad del Agua"   # nombre de calidad_ultimo dentro del mapa
APLICAR = False                                   # pon True cuando el resumen se vea bien


def item_por_titulo(titulo, tipo):
    r = [i for i in gis.content.search(f'title:"{titulo}" owner:{gis.users.me.username}',
                                       item_type=tipo, max_items=50) if i.title == titulo]
    if not r:
        raise ValueError(f"No encontré '{titulo}' ({tipo})")
    if len(r) > 1:
        print(f"Aviso: hay {len(r)} items '{titulo}'; uso el más reciente.")
    return sorted(r, key=lambda i: i.created)[-1]


dash = item_por_titulo(TITULO_DASHBOARD, "Dashboard")
mapa = item_por_titulo(TITULO_MAPA, "Web Map")
hist = item_por_titulo(TITULO_HISTORICO, "Feature Service")

capas_mapa = {l["id"]: l.get("title") for l in mapa.get_data().get("operationalLayers", [])}
nueva_capa = [k for k, t in capas_mapa.items() if t == TITULO_CAPA_MAPA]
if not nueva_capa:
    raise ValueError(f"El mapa no tiene una capa llamada '{TITULO_CAPA_MAPA}'. Capas: {list(capas_mapa.values())}")
nueva_capa = nueva_capa[0]

texto = json.dumps(dash.get_data(), ensure_ascii=False)

# IDs de items y de capas que usa el dashboard
ids_items = set(re.findall(r'"itemId":\s*"([0-9a-f]{32})"', texto))
ids_capas_mapa = set(re.findall(r'"itemId":\s*"' + mapa.id + r'",\s*"layerId":\s*"([^"]+)"', texto))
ids_capas_mapa |= set(re.findall(r'"layerId":\s*"([^"]+)",\s*"itemId":\s*"' + mapa.id + '"', texto))

cambios = {}
for iid in ids_items - {mapa.id, hist.id}:
    viejo = gis.content.get(iid)
    if viejo is None or viejo.title == TITULO_HISTORICO:
        cambios[iid] = hist.id
for lid in ids_capas_mapa:
    if lid not in capas_mapa:
        cambios[lid] = nueva_capa

print("Dashboard:", dash.title, dash.id)
print("Capa nueva en el mapa:", nueva_capa, "| Histórico nuevo:", hist.id)
for a, b in cambios.items():
    print(f"  {a}  ->  {b}  ({texto.count(a)} referencias)")
otros = ids_items - {mapa.id, hist.id} - set(cambios)
if otros:
    print("Items que no toco (revísalos):", otros)
if not cambios:
    print("No hay nada que cambiar.")

if APLICAR and cambios:
    sello = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    copia = f"/arcgis/home/dashboard_respaldo_{sello}.json"
    with open(copia, "w", encoding="utf-8") as fh:
        fh.write(texto)
    for a, b in cambios.items():
        texto = texto.replace(a, b)
    ok = dash.update(data=json.loads(texto))
    print("Actualizado:", ok, "| Respaldo:", copia)
