"""Dashboard local de costos (OPEX, CAPEX, valor presente, equilibrio, rentabilidad y colapso).
Uso (desde la raíz): streamlit run 05_dashboards/local/app_costos.py

Los costos se leen de db/costos.sqlite y se pueden editar en la pestaña "Base de costos": al guardar se escriben en la
base y queda un registro en la tabla historial_cambios. "Restaurar oficiales" reconstruye la base desde las fuentes
(02_base_costos/04_construir_bd.py). Las trayectorias físicas vienen de 05_dashboards/datos/costos_datos.json (paso 03.7).
"""
import sys, pathlib, sqlite3, json, subprocess, datetime, io
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ)); sys.path.insert(0, str(RAIZ / "03_modelo_costos")); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as C
import calculo as K
import pandas as pd, numpy as np, altair as alt, streamlit as st
from _estilo import ESCENARIOS, DOMINIO, RANGO, EMPRESAS, CURVAS

st.set_page_config(page_title="Costos de reposición", layout="wide")
EDITABLES = {"costo_reposicion": ["uf_m"], "costo_falla": ["uf_bajo", "uf_base", "uf_alto"],
             "multas": ["uf_por_falla_AP", "uf_por_obstruccion_AS"], "parametros": ["valor"]}
TABLAS = ["parametros", "costo_reposicion", "costo_falla", "multas", "tasa_reposicion_promedio", "financiero_2025"]

@st.cache_data
def datos(): return K.cargar(C.DASH / "datos" / "costos_datos.json")
def leer_bd():
    with sqlite3.connect(C.BD_COSTOS) as con: return {t: pd.read_sql(f"select * from {t}", con) for t in TABLAS}
def guardar_bd(nuevas, viejas):
    cambios = []
    with sqlite3.connect(C.BD_COSTOS) as con:
        for t, cols in EDITABLES.items():
            n, v = nuevas[t], viejas[t]
            if n[cols].equals(v[cols]): continue
            n.to_sql(t, con, if_exists="replace", index=False); cambios.append(t)
        if cambios:
            con.execute("create table if not exists historial_cambios (fecha text, tablas text, valores text)")
            con.execute("insert into historial_cambios values (?,?,?)", (datetime.datetime.now().isoformat(timespec="seconds"), ",".join(cambios),
                        json.dumps({t: nuevas[t].to_dict("records") for t in cambios}, ensure_ascii=False)))
    return cambios

DAT = datos()
if "bd" not in st.session_state: st.session_state.bd = leer_bd()
BD = st.session_state.bd
r_bd = float(BD["parametros"].set_index("parametro").valor["r_descuento"])

with st.sidebar:
    st.header("Supuestos")
    nivel = st.radio("Costo por falla u obstrucción", ["bajo", "base", "alto"], index=1, horizontal=True)
    curva = st.selectbox("Curva de falla", [c for c in CURVAS if c in DAT["fisico"]], format_func=CURVAS.get)
    H = st.radio("Horizonte de evaluación", DAT["meta"]["horizontes"], format_func=lambda h: f"{h} años ({C.ANIO_BASE + 1}-{C.ANIO_BASE + h})", horizontal=True)
    st.caption(f"Tasa de descuento: {100 * r_bd:.1f} % (se edita en la base). Las multas se muestran siempre en ambos casos: con y sin.")
    if abs(r_bd - DAT["meta"]["r_costo_minimo"]) > 1e-9: st.warning("El costo mínimo se precalculó con r = 7 %: con otra tasa es aproximado.")
    if curva not in DAT["costo_minimo"]: st.info("Esta curva no tiene grilla de costo mínimo; se omite ese escenario.")

@st.cache_data
def calcular(bd_json, nivel, curva, H):
    bd = {k: pd.read_json(io.StringIO(v)) for k, v in bd_json.items()}; out = {}
    for m in (False, True):
        a = K.anual(DAT, bd, curva, nivel, m)
        out[m] = {"a": a, "vp": K.valor_presente(a, H), "rent": K.rentabilidad(DAT, bd, a, C.COSTO_CAPITAL_INTERNACIONAL), "eq": K.equilibrio(DAT, bd, nivel, m, curva, H)}
    return out
R = calcular({k: v.to_json() for k, v in BD.items()}, nivel, curva, H)
def nombre(df): return df.assign(escenario_n=df.escenario.map(ESCENARIOS))

st.title("Costos de reposición y fallas")
st.caption("CAPEX = km repuestos × costo por metro (PR032). OPEX = fallas × costo por evento (+ multas esperadas). Valor presente al 7 % real.")
t0, t1, t2, t3, t4, t5 = st.tabs(["Base de costos", "Valor presente", "Costos anuales", "Costo de equilibrio", "Rentabilidad", "Criterios de colapso"])

with t0:
    st.markdown("Edita las celdas y guarda. Los cálculos de las otras pestañas usan lo que está guardado en `db/costos.sqlite`.")
    nuevas = {}
    for t, cols in EDITABLES.items():
        st.subheader(t.replace("_", " ").capitalize())
        nuevas[t] = st.data_editor(BD[t], key=f"ed_{t}", hide_index=True, width="stretch",
                                   disabled=[c for c in BD[t].columns if c not in cols])
    a, b, _ = st.columns([1, 1, 3])
    if a.button("Guardar en la base", type="primary"):
        ch = guardar_bd(nuevas, BD); st.session_state.bd = leer_bd(); st.cache_data.clear()
        st.success(f"Guardado: {', '.join(ch)}." if ch else "No había cambios."); st.rerun()
    if b.button("Restaurar oficiales"):
        subprocess.run([sys.executable, str(RAIZ / "02_base_costos" / "04_construir_bd.py")], check=True, cwd=RAIZ)
        st.session_state.bd = leer_bd(); st.cache_data.clear(); st.rerun()
    with sqlite3.connect(C.BD_COSTOS) as con:
        try: st.caption("Últimos cambios"); st.dataframe(pd.read_sql("select fecha, tablas from historial_cambios order by fecha desc limit 10", con), hide_index=True)
        except Exception: st.caption("Sin cambios registrados.")

with t1:
    filas = []
    for m in (False, True):
        v = R[m]["vp"].groupby("escenario", as_index=False)[["vp_opex", "vp_capex", "vp_total", "km_repuestos"]].sum()
        v["multas"] = "Con multas" if m else "Sin multas"; filas.append(v)
    v = nombre(pd.concat(filas)); v[["vp_opex", "vp_capex", "vp_total"]] /= 1e6
    largo = v.melt(id_vars=["escenario_n", "multas"], value_vars=["vp_opex", "vp_capex"], var_name="componente", value_name="MM UF")
    largo["componente"] = largo.componente.map({"vp_opex": "OPEX (reparaciones y multas)", "vp_capex": "CAPEX (reposición)"})
    orden = v[v.multas == "Sin multas"].sort_values("vp_total").escenario_n.tolist()
    ch = alt.Chart(largo).mark_bar(stroke="white", strokeWidth=1).encode(
        y=alt.Y("escenario_n:N", sort=orden, title=None, axis=alt.Axis(labelLimit=260)), x=alt.X("MM UF:Q", title=f"Valor presente {H} años, 5 empresas (MM UF)"),
        color=alt.Color("componente:N", title=None, scale=alt.Scale(domain=["CAPEX (reposición)", "OPEX (reparaciones y multas)"], range=["#257de0", "#f47230"]),
                        legend=alt.Legend(orient="top", labelLimit=320)),
        tooltip=["escenario_n", "componente", alt.Tooltip("MM UF:Q", format=",.2f")]
    ).properties(height=260, width=380).facet(column=alt.Column("multas:N", title=None, sort=["Sin multas", "Con multas"]))
    st.altair_chart(ch)
    emp = st.selectbox("Detalle por empresa y red", EMPRESAS)
    for m in (False, True):
        d = nombre(R[m]["vp"][R[m]["vp"].empresa == emp])
        t = d.pivot_table(index="escenario_n", columns="red", values="vp_total") / 1e6; t["Total"] = t.sum(axis=1); t.index.name = "Escenario"
        st.caption(("Con" if m else "Sin") + " multas, MM UF"); st.dataframe(t.sort_values("Total").round(3), width="stretch")

with t2:
    a, b = st.columns(2)
    emp = a.selectbox("Empresa ", ["5 empresas"] + EMPRESAS); m = b.radio("Multas", [False, True], format_func=lambda x: "Con multas" if x else "Sin multas", horizontal=True)
    x = R[m]["a"] if emp == "5 empresas" else R[m]["a"][R[m]["a"].empresa == emp]
    x = nombre(x[x.t <= H].groupby(["escenario", "anio"], as_index=False)[["opex_reparacion", "opex_multas", "capex", "costo"]].sum())
    for col, tit in [("costo", "Costo total anual (miles de UF)"), ("capex", "CAPEX anual (miles de UF)"), ("opex_reparacion", "OPEX de reparaciones (miles de UF)")]:
        y = x.assign(v=x[col] / 1e3)
        st.altair_chart(alt.Chart(y).mark_line(strokeWidth=2).encode(
            x=alt.X("anio:Q", title=None, axis=alt.Axis(format="d")), y=alt.Y("v:Q", title=tit),
            color=alt.Color("escenario_n:N", title=None, scale=alt.Scale(domain=DOMINIO, range=RANGO), legend=alt.Legend(orient="top", columns=4, labelLimit=260)),
            tooltip=["escenario_n", "anio", alt.Tooltip("v:Q", format=",.1f", title=tit)]).properties(height=240), width="stretch")

with t3:
    st.markdown("Cuánto tendría que costar cada falla (u obstrucción) para que reponer preventivamente fuera la política de **costo mínimo** "
                "a la tasa observada de cada empresa (serie SISS 0209, 2023-2025) o a la tasa tarifaria de 1,33 %.")
    for m in (False, True):
        e = R[m]["eq"]
        if not len(e): st.info("Sin grilla de costo mínimo para esta curva."); break
        t = e.pivot_table(index=["red", "empresa"], columns="meta", values=["costo_evento_equilibrio_uf", "veces_actual"])
        t.columns = [f"{'UF por evento' if a == 'costo_evento_equilibrio_uf' else 'veces el actual'} ({'tasa observada' if b == 'tasa_observada' else '1,33 %'})" for a, b in t.columns]
        st.caption(("Con" if m else "Sin") + " multas"); st.dataframe(t.round(1), width="stretch")

with t4:
    m = st.radio("Multas ", [False, True], format_func=lambda x: "Con multas" if x else "Sin multas", horizontal=True)
    x = nombre(R[m]["rent"]); x = x[x.t <= H].assign(roa=lambda d: 100 * d.roa)
    st.altair_chart(alt.Chart(x).mark_line(strokeWidth=2).encode(
        x=alt.X("anio:Q", title=None, axis=alt.Axis(format="d")), y=alt.Y("roa:Q", title="ROA (%)"),
        color=alt.Color("escenario_n:N", title=None, scale=alt.Scale(domain=DOMINIO, range=RANGO), legend=alt.Legend(orient="top", columns=4, labelLimit=260)),
        tooltip=["empresa", "escenario_n", "anio", alt.Tooltip("roa:Q", format=".2f")]
    ).properties(width=300, height=200).facet(facet=alt.Facet("empresa:N", title=None, sort=EMPRESAS), columns=3))
    st.caption("ROA = resultado operacional / activos. Tendencia + delta: los valores de 2025 (series SISS) crecen con el volumen facturado; "
               "se resta el aumento de OPEX respecto del primer año y la depreciación (75 años) del CAPEX adicional sobre la reposición actual.")

with t5:
    st.subheader("A. Económico: cruce de valor presente acumulado")
    a, b, c = st.columns(3)
    ine = a.selectbox("Estrategia inercial o reactiva", K.INERCIALES, index=2, format_func=ESCENARIOS.get)
    m = b.radio("Multas  ", [False, True], format_func=lambda x: "Con multas" if x else "Sin multas", horizontal=True)
    dsc = c.radio("Acumulado", [True, False], format_func=lambda x: "Valor presente (7 %)" if x else "Sin descontar (referencia)", horizontal=True)
    t = K.colapso_costos(R[m]["a"], ine, dsc).assign(preventiva=lambda d: d.preventiva.map(ESCENARIOS))
    st.dataframe(t.pivot_table(index="empresa", columns="preventiva", values="anio_cruce", aggfunc="first"), width="stretch")
    st.caption("Año en que el costo acumulado de la estrategia inercial supera al de la preventiva. «desde el inicio»: ya es más cara el primer año; «no ocurre»: no la supera antes de 2100.")
    st.subheader("B. Financiero: umbrales de rentabilidad")
    k_int = st.select_slider("Costo de capital internacional del agua (B2)", [0.0397, 0.042, 0.0493], value=C.COSTO_CAPITAL_INTERNACIONAL,
                             format_func=lambda v: f"{100 * v:.2f} %")
    t = K.colapso_rentabilidad(R[m]["rent"], C.ROA_PISO_LEGAL, k_int).assign(escenario=lambda d: d.escenario.map(ESCENARIOS))
    for col, tit in [("B1_anio_roa_bajo_legal", "B1 · primer año con ROA bajo 7 % (piso legal, DFL 70)"),
                     ("B2_anio_bajo_costo_capital_int", "B2 · primer año con ROA después de impuestos bajo el costo de capital internacional (sin comprador)"),
                     ("B3_anio_roa_negativo", "B3 · primer año con ROA negativo (insolvencia operacional)")]:
        st.caption(tit)
        st.dataframe(t.pivot_table(index="empresa", columns="escenario", values=col, aggfunc="first").fillna("no ocurre"), width="stretch")
    st.subheader("C. Sostenibilidad del activo")
    km_red = {(r, e): DAT["fisico"][curva][r][e]["sin_reposicion"]["km"][0] for r in DAT["meta"]["redes"] for e in DAT["meta"]["empresas"]}
    sc = K.sostenibilidad(R[m]["a"][R[m]["a"].t <= H], km_red, C.UMBRAL_SOSTENIBILIDAD, C.VIDA_UTIL).assign(escenario=lambda d: d.escenario.map(ESCENARIOS))
    st.dataframe(sc.pivot_table(index=["red", "empresa"], columns="escenario", values="razon_sostenibilidad").round(2), width="stretch")
    st.caption("Reposición promedio del escenario / reposición que exige la vida útil (red / 75). Bajo 0,90 la red se consume más rápido de lo que se repone.")
