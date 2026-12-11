"""Dashboard local de predicción de fallas.   Uso: streamlit run dashboards/local/app_prediccion.py

Lee 05_dashboards/datos/prediccion_indicadores.csv y prediccion_material.csv (los genera 03_modelo_costos/07_exportar_dashboards.py).
Uso (desde la raíz): streamlit run 05_dashboards/local/app_prediccion.py
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as C
import pandas as pd, altair as alt, streamlit as st
from _estilo import ESCENARIOS, DOMINIO, RANGO, EMPRESAS, CURVAS, POR_DEFECTO

st.set_page_config(page_title="Predicción de fallas", layout="wide")
D = C.DASH / "datos"

@st.cache_data
def cargar():
    p = pd.read_csv(D / "prediccion_indicadores.csv"); m = pd.read_csv(D / "prediccion_material.csv")
    for x in (p, m): x["escenario_n"] = x.escenario.map(ESCENARIOS).fillna("Observado 2017-2025")
    return p, m

P, M = cargar()
IND = {
    "fallas": ("Fallas por año", "Número esperado de fallas (AP) u obstrucciones (AS) en el año. Lo observado son los eventos registrados en el PR013 tras el filtro de negocio."),
    "fallas_100km": ("Fallas por 100 km", "Fallas del año divididas por la longitud de la red, por 100 km. Permite comparar empresas de distinto tamaño."),
    "pct_km_con_falla": ("% de longitud con al menos una falla", "Porcentaje de los km de red que están en tramos con una o más fallas en el año. En la proyección se calcula con la binomial negativa (θ del modelo) y la distribución de largos de tramo de cada cohorte."),
    "edad_promedio": ("Edad promedio (años)", "Edad media de la red, ponderada por longitud. Sube un año por año si no se repone; lo repuesto entra con edad 0."),
    "pct_km_mayor75": ("% de km con más de 75 años", "Porcentaje de la red que superó la vida útil del modelo tarifario."),
    "km_rep": ("km repuestos por año", "Longitud renovada cada año según la regla del escenario."),
}

with st.sidebar:
    st.header("Filtros")
    red = st.radio("Red", ["AP", "AS"], format_func=lambda r: "Agua potable (fallas)" if r == "AP" else "Aguas servidas (obstrucciones)")
    curva = st.selectbox("Curva de falla", list(CURVAS), format_func=CURVAS.get)
    disp = [e for e in ESCENARIOS if e != "costo_minimo" or curva in ("base", "alto")]
    escs = st.multiselect("Escenarios", disp, default=[e for e in POR_DEFECTO if e in disp], format_func=ESCENARIOS.get)
    hasta = st.radio("Horizonte", [2075, 2100], format_func=lambda a: f"50 años (hasta {a})" if a == 2075 else f"75 años (hasta {a})", horizontal=True)
    obs = st.checkbox("Mostrar lo observado 2017-2025", True)
    st.caption("Costo mínimo: reposición que minimiza el valor presente con los costos base sin multas.")

def filtrar(df, emp=None):
    x = df[(df.red == red) & (df.anio <= hasta) & ((df.curva == curva) & df.escenario.isin(escs) | (df.escenario == "observado") & obs)]
    return x if emp is None else x[x.empresa == emp]

def escala(df):
    """Leyenda y colores solo de lo que está en pantalla; el color sigue siendo el del escenario."""
    dom = [n for n in DOMINIO if n in set(df.escenario_n)]
    return alt.Scale(domain=dom, range=[RANGO[DOMINIO.index(n)] for n in dom])

def leyenda(df):
    dom = [n for n in DOMINIO if n in set(df.escenario_n)]
    items = "".join(f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:18px">'
                    f'<span style="width:14px;height:3px;background:{RANGO[DOMINIO.index(n)]};display:inline-block"></span>{n}</span>' for n in dom)
    st.markdown(f'<div style="font-size:0.85rem;line-height:1.9">{items}</div>', unsafe_allow_html=True)

def grafico(df, y, titulo, alto=220):
    base = alt.Chart(df).encode(
        x=alt.X("anio:Q", title=None, axis=alt.Axis(format="d", grid=False)),
        y=alt.Y(f"{y}:Q", title=None, scale=alt.Scale(zero=y not in ("edad_promedio",))),
        color=alt.Color("escenario_n:N", title=None, scale=escala(df), legend=None),
        tooltip=[alt.Tooltip("escenario_n:N", title="Escenario"), alt.Tooltip("anio:Q", title="Año"), alt.Tooltip(f"{y}:Q", title=titulo, format=",.2f")])
    return base.mark_line(strokeWidth=2).properties(title=titulo, height=alto)

st.title("Predicción de fallas en redes de agua potable y aguas servidas")
st.caption("Binomial negativa por cohorte (empresa × material × diámetro × edad), proyección física 2026-2100 con envejecimiento y reposición.")
t1, t2, t3, t4 = st.tabs(["Indicadores por empresa", "Comparar empresas", "Por material", "Tabla"])

with t1:
    emp = st.selectbox("Empresa", ["5 empresas"] + EMPRESAS)
    x = filtrar(P, emp)
    ult = x[(x.anio == hasta) & (x.escenario != "observado")].set_index("escenario_n")
    if len(ult):
        st.caption(f"Fallas esperadas en {hasta}" + (" (obstrucciones)" if red == "AS" else ""))
        cols = st.columns(min(4, len(ult)))
        for i, (n, f) in enumerate(ult.iterrows()):
            c = cols[i % len(cols)]
            c.metric(n, f"{f.fallas:,.0f}".replace(",", "."))
            c.caption(f"{f.fallas_100km:.1f} por 100 km · edad media {f.edad_promedio:.0f} años".replace(".", ","))
    leyenda(x)
    a, b = st.columns(2)
    for i, k in enumerate(["fallas", "fallas_100km", "pct_km_con_falla", "edad_promedio"]):
        (a if i % 2 == 0 else b).altair_chart(grafico(x, k, IND[k][0]), width="stretch")
    c, d = st.columns(2)
    c.altair_chart(grafico(x, "pct_km_mayor75", IND["pct_km_mayor75"][0]), width="stretch")
    d.altair_chart(grafico(x[x.escenario != "observado"], "km_rep", IND["km_rep"][0]), width="stretch")
    with st.expander("Qué mide cada indicador"):
        for k, (n, txt) in IND.items(): st.markdown(f"**{n}.** {txt}")

with t2:
    k = st.selectbox("Indicador", list(IND), format_func=lambda k: IND[k][0], index=1)
    x = filtrar(P)[lambda d: d.empresa.isin(EMPRESAS)]
    ch = alt.Chart(x).mark_line(strokeWidth=2).encode(
        x=alt.X("anio:Q", title=None, axis=alt.Axis(format="d")), y=alt.Y(f"{k}:Q", title=IND[k][0]),
        color=alt.Color("escenario_n:N", title=None, scale=escala(x), legend=alt.Legend(orient="top", labelLimit=320)),
        tooltip=["empresa", "escenario_n", "anio", alt.Tooltip(f"{k}:Q", format=",.2f")]
    ).properties(width=300, height=200).facet(facet=alt.Facet("empresa:N", title=None, sort=EMPRESAS), columns=3).resolve_scale(y="independent")
    st.altair_chart(ch)
    st.caption(IND[k][1])

with t3:
    a, b = st.columns(2)
    emp_m = a.selectbox("Empresa ", EMPRESAS); esc_m = b.selectbox("Escenario", [e for e in ESCENARIOS if e != "costo_minimo"], format_func=ESCENARIOS.get, index=0)
    x = M[(M.red == red) & (M.empresa == emp_m) & (M.anio <= hasta) & ((M.escenario == esc_m) | (M.escenario == "observado") & obs)]
    ch = alt.Chart(x).mark_area(opacity=0.9).encode(
        x=alt.X("anio:Q", title=None, axis=alt.Axis(format="d")), y=alt.Y("fallas:Q", title="Fallas por año", stack=True),
        color=alt.Color("material:N", title="Material"), tooltip=["material", "anio", alt.Tooltip("fallas:Q", format=",.1f"), alt.Tooltip("km:Q", format=",.0f")])
    st.altair_chart(ch.properties(height=380), width="stretch")
    st.caption("Curva base. La reposición cambia la composición: lo retirado entra como HDPE (AP) o PVC (AS) con edad 0.")

with t4:
    x = filtrar(P).drop(columns=["escenario_n"])
    st.dataframe(x, width="stretch", hide_index=True)
    st.download_button("Descargar CSV", x.to_csv(index=False).encode("utf-8"), "prediccion_filtrada.csv", "text/csv")
