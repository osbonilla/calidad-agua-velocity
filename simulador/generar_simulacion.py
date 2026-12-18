"""
Simulador de calidad de agua - Red SAICA (7 estaciones; LA TOMA y DAUVIN solo precipitacion)
Genera lecturas cada 10 segundos por estacion, en formato "ancho" (una fila = una estacion en un instante),
listo para un feed HTTP Poller de ArcGIS Velocity.

Los rangos por estacion salen de las mediciones reales (ago-oct 2026, solo calidad "Good"):
mediana y percentiles 5/95. La precipitacion NO venia en los datos: se simula con eventos de lluvia
que suben la turbiedad y bajan un poco el oxigeno y la conductividad.

Uso (desde la raíz del repositorio):
  python simulador/generar_simulacion.py --dia 2026-12-03              -> data/agua.csv (24 h, 8640 pasos x 7 estaciones)
  python simulador/generar_simulacion.py --dia 2026-12-03 --salida data/otro.csv
  python simulador/generar_simulacion.py --ultimos 300                 -> data/latest.csv (últimos 300 s, para HTTP Poller)
El resultado es determinista por dia: regenerar el mismo dia da los mismos valores.
"""
import argparse, csv, math, os, random
from datetime import datetime, timedelta, timezone

PASO_S = 10
TZ_LOCAL = -5  # Ecuador continental

# id: (mediana, p05, p95) por variable. Solo las variables que la estacion mide de verdad
# (DAULE no tiene sensor de temperatura; LA TOMA y DAUVIN solo pluviometro).
PERFIL = {
    "SAICA-020": dict(turb=(35.0, 10.7, 172.6), cond=(0.092, 0.084, 0.113), ph=(6.99, 6.70, 7.34),
                      orp=(692.0, 611.0, 745.0), od=(3.28, 1.21, 5.79), chl=(1.67, 1.16, 3.55)),
    "SAICA-030": dict(turb=(69.0, 10.2, 263.7), cond=(0.100, 0.095, 0.105), ph=(6.70, 6.50, 7.05),
                      orp=(640.0, 517.0, 727.0), temp=(28.0, 27.4, 28.8), od=(3.90, 2.70, 5.60), chl=(0.32, 0.15, 0.53)),
    "SAICA-040": dict(turb=(68.0, 5.6, 395.3), cond=(0.108, 0.087, 0.160), ph=(6.73, 6.37, 7.28),
                      orp=(652.0, 614.0, 685.0), temp=(27.75, 27.25, 28.5), od=(3.48, 2.08, 5.48), chl=(1.40, 0.57, 3.06)),
    "SAICA-060": dict(turb=(41.0, 11.3, 161.0), cond=(0.076, 0.060, 0.086), ph=(6.37, 6.05, 6.97),
                      orp=(163.0, -208.0, 674.0), temp=(27.4, 27.0, 27.9), od=(0.05, 0.03, 3.47), chl=(1.16, 0.13, 6.59)),
    "SAICA-070": dict(turb=(3.1, 0.3, 14.3), cond=(0.100, 0.095, 0.105), ph=(6.60, 6.00, 6.90),
                      orp=(131.0, -155.0, 599.0), temp=(27.5, 26.1, 28.2), od=(0.30, 0.00, 5.20), chl=(5.19, 0.04, 47.7)),
    # Estaciones meteorologicas: solo precipitacion (sin sensores de calidad de agua en los datos)
    "SAICA-010": {},
    "SAICA-050": {},
}
DECIMALES = dict(turb=2, cond=4, ph=2, orp=1, temp=2, od=2, chl=2, lluvia=1)
# Hora local del pico diario y amplitud relativa al rango p05-p95
LOG = {"turb", "chl"}
CICLO = dict(temp=(15, 0.35), od=(15, 0.25), ph=(15, 0.10), chl=(13, 0.15), orp=(9, 0.10))


def cargar_estaciones(ruta):
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def simular_dia(dia, estaciones):
    """Devuelve lista de filas (dict) para las 24 h del dia UTC dado."""
    inicio = datetime(dia.year, dia.month, dia.day, tzinfo=timezone.utc)
    pasos = 86400 // PASO_S
    filas = []
    for est in estaciones:
        sid = est["id_estacion"]
        perfil = PERFIL[sid]
        rng = random.Random(f"{dia.isoformat()}-{sid}")
        # estado AR(1) normalizado por variable
        z = {v: rng.gauss(0, 0.5) for v in perfil}
        lluvia, restante, efecto = 0.0, 0, 0.0
        for i in range(pasos):
            t = inicio + timedelta(seconds=i * PASO_S)
            hora_local = ((t.hour + TZ_LOCAL) % 24) + t.minute / 60
            # --- precipitacion: eventos de 10-90 min, ~2-4 por dia ---
            if restante <= 0 and rng.random() < 1 / 4000:
                restante = rng.randint(60, 540)
                pico = rng.choice([rng.uniform(0.5, 5), rng.uniform(5, 20), rng.uniform(20, 45)])
                dur = restante
            if restante > 0:
                fase = 1 - restante / dur
                lluvia = max(0.0, pico * math.sin(math.pi * fase) + rng.gauss(0, 0.3))
                restante -= 1
            else:
                lluvia = 0.0
            # efecto acumulado de la lluvia (sube rapido, baja lento)
            objetivo = min(lluvia / 25.0, 1.0)
            if objetivo > efecto:
                efecto += (objetivo - efecto) * 0.01   # sube en ~15-20 min
            else:
                efecto *= 0.9993                       # baja en ~2-3 h
            fila = {
                "id_estacion": sid,
                "nombre_estacion": est["nombre_estacion"],
                "latitud": est["latitud"],
                "longitud": est["longitud"],
                "timestamp_ms": int(t.timestamp() * 1000),
                "fecha_hora_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            for v, (med, p05, p95) in perfil.items():
                z[v] = 0.998 * z[v] + rng.gauss(0, 0.045)  # deriva lenta
                ruido = rng.gauss(0, 0.04)                  # ruido del sensor
                if v in LOG:  # variables sesgadas: se simulan en escala logaritmica
                    a, b = math.log(max(p05, 0.1)), math.log(max(p95, 0.2))
                    val = math.exp(math.log(max(med, 0.1)) + (z[v] + ruido) * (b - a) / 3.3)
                else:
                    val = med + (z[v] + ruido) * (p95 - p05) / 3.3
                if v in CICLO and v not in LOG:
                    h_pico, amp = CICLO[v]
                    val += amp * (p95 - p05) / 2 * math.cos(2 * math.pi * (hora_local - h_pico) / 24)
                if v == "turb":
                    val *= 1 + 3 * efecto
                elif v == "od":
                    val -= 0.5 * efecto
                elif v == "cond":
                    val *= 1 - 0.3 * min(efecto, 1)
                lo = 0.0 if v != "orp" else -400.0
                val = max(lo, min(val, p95 * 4 if v != "orp" else 800.0))
                fila[v] = round(val, DECIMALES[v])
            fila["lluvia"] = round(lluvia, 1)
            fila["calidad_dato"] = "Good" if rng.random() > 0.002 else "Comm Failure"
            filas.append(fila)
    filas.sort(key=lambda r: (r["timestamp_ms"], r["id_estacion"]))
    return filas


COLUMNAS = [
    ("id_estacion", "id_estacion"), ("nombre_estacion", "nombre_estacion"),
    ("latitud", "latitud"), ("longitud", "longitud"),
    ("timestamp_ms", "timestamp_ms"), ("fecha_hora_utc", "fecha_hora_utc"),
    ("turb", "turbiedad_ntu"), ("cond", "conductividad_ms_cm"), ("ph", "ph"),
    ("orp", "potencial_redox_mv"), ("temp", "temperatura_agua_c"), ("od", "oxigeno_disuelto_mg_l"),
    ("chl", "clorofila_ug_l"), ("lluvia", "precipitacion_mm_h"), ("calidad_dato", "calidad_dato"),
]


def escribir(filas, ruta):
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([c for _, c in COLUMNAS])
        for r in filas:
            w.writerow([r.get(k, "") for k, _ in COLUMNAS])
    print(f"{ruta}: {len(filas)} filas")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dia", help="YYYY-MM-DD (UTC): genera el dia completo")
    ap.add_argument("--ultimos", type=int, help="segundos hacia atras desde ahora: genera data/latest.csv")
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--estaciones", default=os.path.join(raiz, "data", "estaciones.csv"))
    ap.add_argument("--salida", default=os.path.join(raiz, "data", "agua.csv"), help="CSV de salida para --dia")
    a = ap.parse_args()
    est = cargar_estaciones(a.estaciones)
    if a.dia:
        d = datetime.strptime(a.dia, "%Y-%m-%d").date()
        escribir(simular_dia(d, est), a.salida)
    if a.ultimos:
        ahora = datetime.now(timezone.utc)
        fin = int(ahora.timestamp()) // PASO_S * PASO_S * 1000
        ini = fin - a.ultimos * 1000
        filas = []
        for d in {(ahora - timedelta(seconds=a.ultimos)).date(), ahora.date()}:
            filas += [r for r in simular_dia(d, est) if ini < r["timestamp_ms"] <= fin]
        filas.sort(key=lambda r: (r["timestamp_ms"], r["id_estacion"]))
        escribir(filas, os.path.join(raiz, "data", "latest.csv"))
