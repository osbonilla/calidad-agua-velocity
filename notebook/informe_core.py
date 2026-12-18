# =====================================================================
#  Informe diario de calidad del agua – Red SAICA (río Daule)
#  Lógica de cálculo, gráficos y PDF (independiente de ArcGIS)
# =====================================================================
import io, base64, math
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker
from matplotlib.backends.backend_pdf import PdfPages

TZ = timezone(timedelta(hours=-5))          # Ecuador continental
PASO_S = 10                                  # segundos entre lecturas

# Paleta neutra (Calcite)
TXT, GRIS, LINEA = "#323232", "#6a6a6a", "#d4d4d4"
OK, MAL, WARN = "#35ac46", "#d83020", "#c89806"
COLOR_EST = {"DAULE": "#4fa3e0", "PICHINCHA": "#a86cc1", "COLIMES": "#e5a13a",
             "SANTA LUCIA": "#5fb36a", "DAULE PERIPA": "#e0645c",
             "LA TOMA": "#8c6d4f", "DAUVIN": "#8fa3b3"}
CAT_COLOR = {"Excelente": "#1a9850", "Buena": "#35ac46", "Regular": "#c89806",
             "Marginal": "#e07a2f", "Pobre": "#d83020"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": TXT,
    "axes.edgecolor": LINEA, "axes.labelcolor": GRIS, "axes.titlesize": 10,
    "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": GRIS, "ytick.color": GRIS, "axes.grid": True,
    "grid.color": "#ececec", "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
})

EXC = ["exc_ph", "exc_od", "exc_turb", "exc_ce", "exc_chl"]


def categoria(i):
    if i is None or (isinstance(i, float) and math.isnan(i)):
        return "—"
    return ("Excelente" if i >= 95 else "Buena" if i >= 80 else
            "Regular" if i >= 65 else "Marginal" if i >= 45 else "Pobre")


def preparar(df):
    """Normaliza la fecha a datetime local y ordena."""
    df = df.copy()
    t = df["timestamp_ms"]
    if pd.api.types.is_numeric_dtype(t):
        t = pd.to_datetime(t, unit="ms", utc=True)
    else:
        t = pd.to_datetime(t, utc=True)
    df["t"] = t.dt.tz_convert(TZ)
    return df.sort_values(["id_estacion", "t"]).reset_index(drop=True)


def ccme(g):
    """ICA CCME del periodo a partir de las excursiones por lectura."""
    cols = [c for c in EXC if c in g and g[c].notna().any()]
    if len(cols) < 3:
        return np.nan, np.nan, np.nan, np.nan
    tests = sum(g[c].notna().sum() for c in cols)
    fails = sum((g[c] > 0).sum() for c in cols)
    F1 = sum((g[c] > 0).any() for c in cols) / len(cols) * 100
    F2 = fails / tests * 100
    nse = sum(g[c][g[c] > 0].sum() for c in cols) / tests
    F3 = nse / (0.01 * nse + 0.01)
    return round(100 - math.sqrt(F1**2 + F2**2 + F3**2) / 1.732, 1), F1, F2, F3


def pct(cond, valid):
    v = valid.sum()
    return np.nan if v == 0 else round(cond[valid].sum() / v * 100, 1)


def eventos_criticos(g, tolerancia_min=5, minimo_min=1):
    """Agrupa lecturas 'Crítico' en eventos. Huecos < tolerancia_min no cortan el evento;
    se ignoran eventos más cortos que minimo_min. Devuelve (n, minutos totales, evento más largo)."""
    t = g.loc[g["estado_calidad"] == "Crítico", "t"]
    if t.empty:
        return 0, 0.0, 0.0
    corte = t.diff() > pd.Timedelta(minutes=tolerancia_min)
    grupo = corte.cumsum()
    dur = t.groupby(grupo).agg(lambda s: (s.max() - s.min()).total_seconds() / 60 + PASO_S / 60)
    dur = dur[dur >= minimo_min]
    total = len(t) * PASO_S / 60
    return int(len(dur)), round(total, 0), round(dur.max() if len(dur) else 0, 0)


def resumen_por_estacion(df):
    filas = []
    for (sid, nom), g in df.groupby(["id_estacion", "nombre_estacion"]):
        ica, F1, F2, F3 = ccme(g)
        lluvia = g["precipitacion_mm_h"].fillna(0)
        n_ev, min_crit, ev_max = eventos_criticos(g)
        f = {
            "id": sid, "estacion": nom, "lecturas": len(g),
            "ica_24h": ica, "categoria": categoria(ica),
            "ica_min": g["ica_inst"].min(), "ica_max": g["ica_inst"].max(),
            "cumple_turb": pct(g["turbiedad_ntu"] <= 100, g["turbiedad_ntu"].notna()),
            "cumple_od_sat": pct(g["od_saturacion_pct"] > 80, g["od_saturacion_pct"].notna()),
            "cumple_od_mg": pct(g["oxigeno_disuelto_mg_l"] >= 3, g["oxigeno_disuelto_mg_l"].notna()),
            "cumple_ph": pct(g["ph"].between(6.5, 9), g["ph"].notna()),
            "cumple_ce": pct(g["conductividad_ms_cm"] <= 0.7, g["conductividad_ms_cm"].notna()),
            "eventos_criticos": n_ev, "min_critico": min_crit, "evento_mas_largo": ev_max,
            "lluvia_max": round(lluvia.max(), 1),
            "lluvia_acum": round((lluvia * PASO_S / 3600).sum(), 1),
        }
        for c, nombre in [("turbiedad_ntu", "turb"), ("oxigeno_disuelto_mg_l", "od"),
                          ("od_saturacion_pct", "odsat"), ("ph", "ph"),
                          ("conductividad_ms_cm", "ce"), ("temperatura_agua_c", "temp"),
                          ("clorofila_ug_l", "chl")]:
            s = g[c]
            f[f"{nombre}_min"], f[f"{nombre}_prom"], f[f"{nombre}_max"] = s.min(), s.mean(), s.max()
        filas.append(f)
    r = pd.DataFrame(filas)
    calidad = r[r["ica_24h"].notna()].sort_values("ica_24h")
    meteo = r[r["ica_24h"].isna()]
    return pd.concat([calidad, meteo]).reset_index(drop=True)


def hallazgos(res, df):
    """Frases clave automáticas para el resumen."""
    q = res[res["ica_24h"].notna()]
    out = []
    if len(q):
        peor, mejor = q.iloc[0], q.iloc[-1]
        out.append(f"ICA promedio de la red: {q['ica_24h'].mean():.1f} ({categoria(q['ica_24h'].mean())}).")
        out.append(f"Estación con peor calidad: {peor['estacion']} (ICA {peor['ica_24h']:.1f}, {peor['categoria']}); "
                   f"mejor: {mejor['estacion']} (ICA {mejor['ica_24h']:.1f}).")
        sin_od = q[q["cumple_od_sat"] < 50]["estacion"].tolist()
        if sin_od:
            out.append("Oxígeno disuelto por debajo del 80 % de saturación (Tabla 2) más de la mitad del periodo en: "
                       + ", ".join(sin_od) + ".")
        turb = q[q["cumple_turb"] < 100].sort_values("cumple_turb")
        if len(turb):
            out.append("Turbiedad sobre 100 UNT (Tabla 1) en: " + ", ".join(
                f"{r.estacion} ({100 - r.cumple_turb:.0f} % del tiempo)" for r in turb.itertuples()) + ".")
        tot_ev = int(q["eventos_criticos"].sum())
        out.append(f"Eventos en estado crítico: {tot_ev} en total"
                   + (f"; el más largo duró {q['evento_mas_largo'].max():.0f} min." if tot_ev else "."))
    ll = res.sort_values("lluvia_acum", ascending=False).iloc[0]
    if ll["lluvia_acum"] > 0:
        out.append(f"Mayor lluvia acumulada: {ll['estacion']} con {ll['lluvia_acum']:.1f} mm "
                   f"(intensidad máxima {ll['lluvia_max']:.1f} mm/h).")
    else:
        out.append("No se registró precipitación en la red.")
    return out


# ------------------------------------------------------------------ gráficos
def _resolucion(df):
    """Agregación y formato de eje según la duración del periodo."""
    dias = (df["t"].max() - df["t"].min()).total_seconds() / 86400
    if dias > 2:
        dias_es = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
        fmt = matplotlib.ticker.FuncFormatter(
            lambda x, _: (lambda d: f"{dias_es[d.weekday()]} {d.day:02d}")(mdates.num2date(x, tz=TZ)))
        return "1h", "3h", fmt
    return "5min", "15min", mdates.DateFormatter("%H:%M", tz=TZ)


def _serie(ax, df, campo, titulo, unidad, guias=(), bandas=(), ylim=None, freq=None):
    q = df[df[campo].notna()]
    freq_auto, _, fmt_eje = _resolucion(df)
    freq = freq or freq_auto
    for nom, g in q.groupby("nombre_estacion"):
        s = g.set_index("t")[campo].resample(freq).mean()
        ax.plot(s.index, s.values, lw=1.4, color=COLOR_EST.get(nom, GRIS), label=nom)
    for y0, y1, c in bandas:
        ax.axhspan(y0, y1, color=c, alpha=0.07, lw=0)
    for y, c, txt in guias:
        ax.axhline(y, color=c, lw=1, ls="--")
        ax.annotate(txt, (1, y), xycoords=("axes fraction", "data"), xytext=(-2, 3),
                    textcoords="offset points", ha="right", fontsize=7, color=c)
    ax.set_title(titulo)
    ax.set_ylabel(unidad)
    if ylim:
        ax.set_ylim(*ylim)
    ax.xaxis.set_major_formatter(fmt_eje)


def grafico_ica(ax, df):
    _serie(ax, df, "ica_inst", "Índice de calidad CCME", "ICA (0–100)",
           guias=[(45, MAL, "Pobre < 45"), (65, "#e07a2f", "Marginal < 65"), (80, OK, "Buena ≥ 80")],
           bandas=[(0, 45, MAL), (45, 65, "#e07a2f"), (65, 80, WARN), (80, 100, OK)], ylim=(0, 100))
    ax.legend(ncol=5, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12))


def grafico_turb(ax, df):
    _serie(ax, df, "turbiedad_ntu", "Turbiedad", "NTU",
           guias=[(100, MAL, "Límite Tabla 1: 100 UNT")])
    ax.set_ylim(bottom=0)


def grafico_od(ax, df):
    _serie(ax, df, "od_saturacion_pct", "Oxígeno disuelto", "% saturación",
           guias=[(80, OK, "Mínimo Tabla 2: 80 %")], bandas=[(0, 80, MAL)], ylim=(0, 100))


def grafico_lluvia(ax, df):
    q = df.copy()
    _, freq_ll, fmt_eje = _resolucion(df)
    piv = (q.set_index("t").groupby("nombre_estacion")["precipitacion_mm_h"]
           .resample(freq_ll).mean().unstack(0).fillna(0))
    ancho = pd.Timedelta(freq_ll) / pd.Timedelta(days=1)
    base = np.zeros(len(piv))
    for i, col in enumerate(piv.columns):
        ax.bar(piv.index, piv[col], width=ancho, bottom=base, color=COLOR_EST.get(col, "#9e9e9e"),
               label=col, linewidth=0)
        base += piv[col].to_numpy()
    ax.set_title(f"Precipitación (promedio cada {freq_ll.replace('min', ' min').replace('h', ' h')}, apilado por estación)")
    ax.set_ylabel("mm/h")
    ax.xaxis.set_major_formatter(fmt_eje)
    ax.legend(ncol=7, fontsize=6.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12))


def fig_png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return b.getvalue()


# ------------------------------------------------------------------ PDF
def _fmt(v, d=1, suf=""):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{d}f}{suf}"


def _tabla(ax, cab, filas, anchos, colores=None, y0=1.0, alto_fila=0.055):
    ax.axis("off")
    x = np.cumsum([0] + anchos[:-1])
    for j, h in enumerate(cab):
        ax.text(x[j], y0, h, fontsize=7.2, color=GRIS, va="top", transform=ax.transAxes)
    hdr = 0.06 if any("\n" in h for h in cab) else 0.035
    ax.plot([0, 1], [y0 - hdr] * 2, color=LINEA, lw=0.8, transform=ax.transAxes)
    for i, fila in enumerate(filas):
        y = y0 - hdr - 0.015 - i * alto_fila
        for j, v in enumerate(fila):
            c = colores[i][j] if colores and colores[i][j] else TXT
            peso = "bold" if j == 0 else "normal"
            ax.text(x[j], y, v, fontsize=8, color=c, va="top", weight=peso, transform=ax.transAxes)
        ax.plot([0, 1], [y - alto_fila + 0.012] * 2, color="#eeeeee", lw=0.6, transform=ax.transAxes)


def _color_pct(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return GRIS
    return OK if v >= 95 else WARN if v >= 50 else MAL


def generar_pdf(ruta, df, res, periodo_txt, generado_txt, titulo="Informe diario de calidad del agua"):
    A4 = (8.27, 11.69)
    q = res[res["ica_24h"].notna()]
    with PdfPages(ruta) as pdf:
        # ---------- Página 1: resumen
        fig = plt.figure(figsize=A4)
        fig.text(0.07, 0.95, titulo, fontsize=17, weight="bold")
        fig.text(0.07, 0.925, "Red SAICA · río Daule · Norma AM 097-A (Anexo 1, Libro VI TULSMA) · Índice CCME",
                 fontsize=8.5, color=GRIS)
        fig.text(0.07, 0.905, f"Periodo: {periodo_txt}", fontsize=8.5, color=GRIS)
        fig.add_artist(plt.Line2D([0.07, 0.93], [0.893, 0.893], color=LINEA, lw=0.8))

        # tarjetas KPI
        ica_red = q["ica_24h"].mean() if len(q) else np.nan
        kpis = [("ICA promedio de la red", _fmt(ica_red), categoria(ica_red), CAT_COLOR.get(categoria(ica_red), GRIS)),
                ("Estaciones en Pobre/Marginal", f"{(q['ica_24h'] < 65).sum()} / {len(q)}", "según ICA 24 h", GRIS),
                ("Eventos críticos", f"{int(q['eventos_criticos'].sum())}", "Tabla 1 o Tabla 3", GRIS),
                ("Lluvia máxima", _fmt(res['lluvia_max'].max(), 1, " mm/h"),
                 f"acum. máx. {_fmt(res['lluvia_acum'].max(), 1, ' mm')}", GRIS)]
        for k, (lab, val, sub, col) in enumerate(kpis):
            x0 = 0.07 + k * 0.218
            fig.add_artist(plt.Rectangle((x0, 0.79), 0.2, 0.085, fill=False, ec=LINEA, lw=0.8,
                                         transform=fig.transFigure))
            fig.text(x0 + 0.012, 0.86, lab, fontsize=7.2, color=GRIS)
            fig.text(x0 + 0.012, 0.817, val, fontsize=17, weight="bold")
            fig.text(x0 + 0.012, 0.8, sub, fontsize=7.2, color=col)

        # hallazgos
        fig.text(0.07, 0.76, "Hallazgos principales", fontsize=10.5, weight="bold")
        y = 0.738
        import textwrap
        for h in hallazgos(res, df):
            for k, linea in enumerate(textwrap.wrap(h, 105)):
                fig.text(0.075, y, ("•  " if k == 0 else "    ") + linea, fontsize=8.3)
                y -= 0.017
            y -= 0.004

        # tabla de cumplimiento
        fig.text(0.07, y - 0.012, "Cumplimiento por estación (% del tiempo dentro de la norma)",
                 fontsize=10.5, weight="bold")
        ax = fig.add_axes([0.07, 0.06, 0.86, y - 0.09])
        cab = ["Estación", "ICA 24 h", "Categoría", "Turb.\nT1", "OD %sat\nT2", "OD mg/L\nT3",
               "pH\nT2", "CE\nT4", "Eventos\ncríticos", "Lluvia\nacum."]
        filas, cols = [], []
        for r in res.itertuples():
            filas.append([r.estacion, _fmt(r.ica_24h), r.categoria,
                          _fmt(r.cumple_turb, 0, " %"), _fmt(r.cumple_od_sat, 0, " %"),
                          _fmt(r.cumple_od_mg, 0, " %"), _fmt(r.cumple_ph, 0, " %"),
                          _fmt(r.cumple_ce, 0, " %"),
                          "—" if math.isnan(r.ica_24h) else str(int(r.eventos_criticos)),
                          _fmt(r.lluvia_acum, 1, " mm")])
            cols.append([None, None, CAT_COLOR.get(r.categoria, GRIS),
                         _color_pct(r.cumple_turb), _color_pct(r.cumple_od_sat), _color_pct(r.cumple_od_mg),
                         _color_pct(r.cumple_ph), _color_pct(r.cumple_ce), None, None])
        _tabla(ax, cab, filas, [0.17, 0.08, 0.1, 0.08, 0.09, 0.09, 0.07, 0.07, 0.09, 0.08], cols,
               y0=1.0, alto_fila=min(0.075, 0.85 / max(len(filas), 1)))
        fig.text(0.07, 0.035, "Verde ≥ 95 % del tiempo en norma · Amarillo 50–95 % · Rojo < 50 %. "
                 "Estaciones LA TOMA y DAUVIN: solo precipitación.", fontsize=7, color=GRIS)
        fig.text(0.93, 0.02, generado_txt, fontsize=6.5, color=GRIS, ha="right")
        pdf.savefig(fig); plt.close(fig)

        # ---------- Página 2: ICA + turbiedad
        fig, axs = plt.subplots(2, 1, figsize=A4, gridspec_kw={"hspace": 0.45})
        fig.subplots_adjust(left=0.1, right=0.93, top=0.93, bottom=0.07)
        fig.text(0.07, 0.965, "Evolución del periodo", fontsize=13, weight="bold")
        grafico_ica(axs[0], df)
        grafico_turb(axs[1], df)
        pdf.savefig(fig); plt.close(fig)

        # ---------- Página 3: OD + lluvia
        fig, axs = plt.subplots(2, 1, figsize=A4, gridspec_kw={"hspace": 0.45})
        fig.subplots_adjust(left=0.1, right=0.93, top=0.93, bottom=0.07)
        grafico_od(axs[0], df)
        grafico_lluvia(axs[1], df)
        pdf.savefig(fig); plt.close(fig)

        # ---------- Página 4: estadísticas
        fig = plt.figure(figsize=(A4[1], A4[0]))          # horizontal
        fig.text(0.05, 0.93, "Estadísticas por parámetro (mín / prom / máx)", fontsize=13, weight="bold")
        ax = fig.add_axes([0.05, 0.15, 0.9, 0.72])
        cab = ["Estación", "Turbiedad\nNTU", "OD\nmg/L", "OD\n% sat.", "pH", "CE\nmS/cm", "Temp.\n°C", "Clorofila\nµg/L"]
        filas = []
        for r in q.itertuples():
            d = r._asdict()
            mm = lambda p, dec: f"{_fmt(d[p+'_min'], dec)} / {_fmt(d[p+'_prom'], dec)} / {_fmt(d[p+'_max'], dec)}"
            filas.append([r.estacion, mm("turb", 0), mm("od", 1), mm("odsat", 0), mm("ph", 2),
                          mm("ce", 3), mm("temp", 1), mm("chl", 1)])
        _tabla(ax, cab, filas, [0.12, 0.13, 0.12, 0.11, 0.14, 0.16, 0.12, 0.1], y0=1.0, alto_fila=0.1)
        fig.text(0.05, 0.08, "Límites AM 097-A: Turbiedad ≤ 100 UNT (T1) · OD > 80 % sat. (T2) · OD ≥ 3 mg/L (T3) · "
                 "pH 6–9 (T1) / 6,5–9 (T2) · CE ≤ 0,7 mS/cm (T4). Clorofila ≤ 8 µg/L: objetivo técnico.",
                 fontsize=7, color=GRIS)
        fig.text(0.95, 0.03, generado_txt, fontsize=6.5, color=GRIS, ha="right")
        pdf.savefig(fig); plt.close(fig)


# ------------------------------------------------------------------ HTML (correo)
def generar_html(df, res, periodo_txt, cid="grafico_ica", titulo="Informe diario de calidad del agua"):
    """Devuelve (html, png). El PNG se adjunta al correo con Content-ID = cid."""
    fig, ax = plt.subplots(figsize=(8, 3.2))
    grafico_ica(ax, df)
    png = fig_png(fig)
    filas = "".join(
        f"<tr><td style='padding:6px 8px;border-bottom:1px solid #eee;font-weight:600'>{r.estacion}</td>"
        f"<td style='padding:6px 8px;border-bottom:1px solid #eee;text-align:right'>{_fmt(r.ica_24h)}</td>"
        f"<td style='padding:6px 8px;border-bottom:1px solid #eee;color:{CAT_COLOR.get(r.categoria, GRIS)}'>{r.categoria}</td>"
        f"<td style='padding:6px 8px;border-bottom:1px solid #eee;text-align:right'>{_fmt(r.cumple_turb,0,' %')}</td>"
        f"<td style='padding:6px 8px;border-bottom:1px solid #eee;text-align:right'>{_fmt(r.cumple_od_sat,0,' %')}</td>"
        f"<td style='padding:6px 8px;border-bottom:1px solid #eee;text-align:right'>{_fmt(r.lluvia_acum,1,' mm')}</td></tr>"
        for r in res.itertuples())
    lis = "".join(f"<li style='margin-bottom:4px'>{h}</li>" for h in hallazgos(res, df))
    th = "style='text-align:left;padding:6px 8px;color:#6a6a6a;font-weight:400;border-bottom:1px solid #d4d4d4'"
    html = f"""<div style="font-family:'Avenir Next',Segoe UI,Arial,sans-serif;color:#323232;max-width:760px">
<h2 style="margin:0 0 2px 0;font-weight:600">{titulo}</h2>
<div style="color:#6a6a6a;font-size:13px">Red SAICA · río Daule · {periodo_txt}</div>
<h3 style="font-size:15px;margin:18px 0 6px 0">Hallazgos principales</h3>
<ul style="font-size:13px;padding-left:18px;margin:0">{lis}</ul>
<h3 style="font-size:15px;margin:18px 0 6px 0">Resumen por estación</h3>
<table style="border-collapse:collapse;font-size:13px;width:100%">
<tr><th {th}>Estación</th><th {th}>ICA 24 h</th><th {th}>Categoría</th><th {th}>Turbiedad en norma</th>
<th {th}>OD en norma</th><th {th}>Lluvia acum.</th></tr>{filas}</table>
<img src="cid:{cid}" style="width:100%;margin-top:16px">
<p style="color:#6a6a6a;font-size:12px">El informe completo en PDF va adjunto.</p></div>"""
    return html, png
