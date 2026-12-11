"""
Fase 7 — Resultados del modelo de costos para el informe (objetivos específicos 3 y 4).

Tablas
  T7_1  valor presente por escenario, 5 empresas, AP + AS, horizontes 35/50/75, con y sin multas
  T7_2  valor presente por empresa y escenario (50 años, sin multas)
  T7_3  costo de equilibrio: cuánto tendría que costar una falla para que lo óptimo fuera reponer como hoy o al 1,33 %
  T7_4  criterios de colapso por empresa (escenario inercial)
  T7_5  sensibilidad al piso de crecimiento (curvas 0,5 %, 0,87 %, 1,4 % y alta): fallas, VP y costo de equilibrio
  T7_6  umbral de reposición con valores de referencia de k y r (sin depender de los costos chilenos):
        qué parte de la red AP tendría una tasa de fallas sobre el umbral hoy, en 2050 y en 2075
Figuras
  F7_1  tasa de reposición óptima según la razón de costos k (con el k actual y las tasas de referencia)
  F7_2  ROA proyectado por empresa: inercial, tarifario y sin reposición, con los umbrales B1 y B2
  F7_3  distribución de la tasa de fallas de la red AP (por km) en 2025, 2050 y 2075, con los umbrales de T7_6

Uso:     python 04_analisis/fase7_costos/fase7.py   (requiere haber corrido 03_modelo_costos completo)
Salidas: resultados/analisis/fase7/
"""
# %%
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config as C  # noqa: E402
from comun import COLOR_EMP, estilo_figuras, leer_bd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = C.RES_ANALISIS / "fase7"
OUT.mkdir(parents=True, exist_ok=True)
plt = estilo_figuras()
M = C.RES_MODELO
NOMBRE_ESC = {"sin_reposicion": "Sin reposición", "costo_minimo": "Costo mínimo", "promedio_riesgo": "Inercial (riesgo)",
              "promedio_edad": "Inercial (edad)", "bajo_05": "Bajo 0,5 %", "necesidad_75": "Necesidad por edad",
              "necesidad_suavizada": "Necesidad suavizada",
              "uno_pct": "1 %", "tarifario": "Tarifario 1,33 %"}
ORDEN = list(NOMBRE_ESC)


def guardar(df, nombre):
    df.to_csv(OUT / nombre, index=False, encoding="utf-8-sig")


# %% T7_1 y T7_2: valor presente
vp = pd.read_parquet(M / "vp_escenarios.parquet")
b = vp[(vp.curva == "base") & (vp.nivel_costo == "base")]
t1 = b.groupby(["horizonte", "multas", "escenario"])[["vp_opex", "vp_capex", "vp_total"]].sum().div(1e6).reset_index()
t1 = t1.pivot_table(index="escenario", columns=["horizonte", "multas"], values="vp_total").reindex(ORDEN)
t1.columns = [f"VP_{h}a_{'con' if m else 'sin'}_multas_MMUF" for h, m in t1.columns]
t1.index = t1.index.map(NOMBRE_ESC)
guardar(t1.round(2).reset_index(), "T7_1_vp_escenarios.csv")
t2 = b[(b.horizonte == 50) & (~b.multas)].groupby(["empresa", "escenario"])[["vp_opex", "vp_capex", "vp_total"]].sum().div(1e6).reset_index()
t2 = t2.pivot_table(index="empresa", columns="escenario", values="vp_total")[["costo_minimo", "promedio_riesgo", "necesidad_75", "necesidad_suavizada", "tarifario"]]
t2 = t2.reindex(C.EMPRESAS).rename(columns=NOMBRE_ESC)
guardar(t2.round(2).reset_index(), "T7_2_vp_empresa_50a.csv")
print(t1.round(2).to_string(), "\n", t2.round(2).to_string())

# %% T7_3: costo de equilibrio (curva base, 50 años)
eq = pd.read_parquet(M / "equilibrio.parquet")
e = eq[(eq.curva == "base") & (eq.horizonte == 50)]
t3 = e.pivot_table(index=["red", "empresa"], columns="meta", values=["k_actual_m", "costo_evento_equilibrio_uf", "veces_actual"]).round(1)
t3.columns = [f"{a}_{m}" for a, m in t3.columns]
guardar(t3.reset_index(), "T7_3_equilibrio_50a.csv")
print(t3.to_string())

# %% T7_4: colapso
col = pd.read_csv(M / "colapso_resumen.csv")
guardar(col, "T7_4_colapso_resumen.csv")
B = pd.read_csv(M / "colapso_B_rentabilidad.csv")
guardar(B[~B.multas & B.escenario.isin(["promedio_riesgo", "tarifario", "sin_reposicion", "necesidad_75"])], "T7_4b_colapso_B_escenarios.csv")
print(col.to_string(index=False))

# %% T7_5: sensibilidad al piso de crecimiento (el supuesto que más pesa en el largo plazo)
fis = pd.read_parquet(M / "fisico_escenarios.parquet")
f = fis[fis.escenario.isin(["sin_reposicion", "promedio_riesgo"])].groupby(["curva", "red", "escenario", "anio"]).fallas.sum().unstack("anio")
f0 = f[C.ANIO_BASE + 1]
mult = pd.DataFrame({f"multiplicador_{C.ANIO_BASE + h}": f[C.ANIO_BASE + h] / f0 for h in C.HORIZONTES})
vpc = vp[(vp.nivel_costo == "base") & (~vp.multas) & (vp.horizonte == 50) & vp.escenario.isin(["promedio_riesgo", "tarifario", "costo_minimo"])]
vpc = vpc.groupby(["curva", "red", "escenario"]).vp_total.sum().div(1e6).unstack("escenario").add_prefix("VP50_")
keq = eq[(eq.horizonte == 50) & (eq.meta == "tasa_observada")].groupby(["curva", "red"]).agg(
    costo_eq_min_uf=("costo_evento_equilibrio_uf", "min"), costo_eq_max_uf=("costo_evento_equilibrio_uf", "max"))
t5 = mult.xs("sin_reposicion", level="escenario").join(vpc).join(keq).reset_index()
guardar(t5.round(3), "T7_5_sensibilidad_piso.csv")
print(t5.round(2).to_string(index=False))

# %% F7_1: tasa óptima según k (curva base, 50 años), 5 empresas, AP y AS
rk = pd.read_csv(M / "reposicion_optima_vs_k.csv")
rk = rk[(rk.curva == "base") & (rk.horizonte == 50)]
cf = leer_bd("costo_falla").set_index(["red", "evento"]).uf_base
cr = leer_bd("costo_reposicion").set_index(["empresa", "red"]).uf_m
obs = leer_bd("tasa_reposicion_promedio").set_index(["empresa", "red"]).pct
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True)
for ax, red in zip(axs, C.REDES):
    for emp, s in rk[rk.red == red].groupby("empresa"):
        s = s.sort_values("k")
        ax.plot(s.k, s.tasa_pct, color=COLOR_EMP[emp], lw=1.3, label=emp)
    p_col = leer_bd("parametros").set_index("parametro").valor["p_colapso_AS"]
    c_ev = cf[("AP", "reparacion_falla")] if red == "AP" else (1 - p_col) * cf[("AS", "limpieza_obstruccion")] + p_col * cf[("AS", "colapso_colector")]
    k_act = c_ev / cr.xs(red, level="red")   # banda gris: el k actual de las cinco empresas
    ax.axvspan(k_act.min(), k_act.max(), color="grey", alpha=0.25, lw=0)
    ax.axhline(100 / C.VIDA_UTIL, color="black", lw=0.8, ls="--")
    ax.axhline(obs.xs(red, level="red").mean(), color="black", lw=0.8, ls=":")
    ax.set_xscale("log")
    ax.set_title("Agua potable" if red == "AP" else "Alcantarillado", fontsize=9)
    ax.set_xlabel("k = costo por evento / costo por metro (m)")
axs[0].set_ylabel("Reposición óptima promedio (% anual)")
axs[0].text(1.1, 100 / C.VIDA_UTIL + 0.25, "1,33 % (tarifario)", fontsize=7)
axs[0].text(1.1, obs.xs("AP", level="red").mean() + 0.2, "observada 2023-2025", fontsize=7)
axs[1].legend(frameon=False, fontsize=6.5, loc="upper left")
fig.savefig(OUT / "F7_1_reposicion_optima_vs_k.png")

# %% F7_2: ROA proyectado
r = pd.read_parquet(M / "rentabilidad.parquet")
r = r[~r.multas]
fig, axs = plt.subplots(1, 5, figsize=(9.5, 2.8), sharey=True)
for ax, emp in zip(axs, C.EMPRESAS):
    for esc, ls in [("sin_reposicion", ":"), ("promedio_riesgo", "-"), ("tarifario", "--")]:
        s = r[(r.empresa == emp) & (r.escenario == esc)].sort_values("anio")
        ax.plot(s.anio, 100 * s.roa, color=COLOR_EMP[emp], ls=ls, lw=1.2, label=NOMBRE_ESC[esc])
    ax.axhline(100 * C.ROA_PISO_LEGAL, color="grey", lw=0.7)
    # B2 compara el ROA después de impuestos con 4,2 %; en la escala del ROA antes de impuestos el umbral es 4,2 % / factor
    factor = leer_bd("financiero_2025").set_index("empresa").factor_impuesto[emp]
    ax.axhline(100 * C.COSTO_CAPITAL_INTERNACIONAL / factor, color="grey", lw=0.7, ls="--")
    ax.set_title(emp, fontsize=8.5)
    ax.set_ylim(0, 14)
axs[0].set_ylabel("ROA proyectado (%)")
axs[0].legend(frameon=False, fontsize=6.5, loc="lower left")
fig.savefig(OUT / "F7_2_roa_proyectado.png")
print("Figuras en", OUT)


# %% T7_6 y F7_3: umbral con valores de referencia (comentario de la profesora: "si el parámetro que optimiza es una
# razón, usa valores de referencia y no dependas de los datos").
# La regla de reposición del modelo es k·λ ≥ ln(1+r): reponer un metro conviene cuando el costo esperado de sus fallas en
# un año supera el interés de adelantar la inversión. Es el umbral de Shamir y Howard (1979), que Loganathan et al. (2002)
# llaman "threshold break rate". Como k = c_F / c_R se mide en metros, no tiene moneda y se puede tomar de otros países.
# Fuentes de k (detalle en docs/08_revision_literatura.md):
#   - observado:   50 UF por falla / costo de reposición por metro de cada empresa (PR032) → 5,9 a 8,1 m
#   - Barfuss (2023), EE.UU. y Canadá: ~10.000 USD por rotura y ~1 millón USD por milla (621 USD/m) → ~16 m
#   - Snider (2021), ciudad canadiense: 7.000 CAD por reparación y 250 CAD/m (150 mm) o 400 CAD/m (300 mm) → 28 y 17,5 m
# Tasas: 3 % (Snider), 4,2 % (CMA 2026, costo de capital real del agua en Inglaterra), 6 % (tasa social de descuento de
# Chile) y 7 % (piso del DFL 70). Umbral no económico: 0,125 roturas/km/año (AWWA 2001, citado por Snider 2021).
# Ojo: λ aquí es el promedio de la cohorte (empresa × material × diámetro × edad); dentro de una cohorte hay tramos con
# más fallas que el promedio, así que la parte de la red sobre el umbral a nivel de tramo puede ser algo mayor.
K_REF = [("Observado Chile (PR032), mediana", 7.0), ("Barfuss (2023), EE.UU.-Canadá", 16.0),
         ("Snider (2021), 300 mm", 17.5), ("Snider (2021), 150 mm", 28.0)]
R_REF = [0.03, C.COSTO_CAPITAL_INTERNACIONAL, 0.06, C.R_DESCUENTO]
ANIOS_REF = [C.ANIO_BASE, C.ANIO_BASE + 25, C.ANIO_BASE + 50]


def lambda_red(red, curva_archivo, anio):
    """Tasa de fallas (por km y año) y largo de cada bloque cohorte-edad si la red no se repone desde el año base."""
    p = C.insumos("base") / red
    lam = pd.read_csv(p / curva_archivo).set_index(["cohorte_id", "edad"]).lambda_per_km
    ed = pd.read_csv(p / "edad_inicial.csv")
    ed = ed[ed.long_block_m > 0].copy()
    ed["edad"] = np.minimum(ed.edad + (anio - C.ANIO_BASE), lam.index.get_level_values("edad").max())
    ed["lam"] = lam.reindex(pd.MultiIndex.from_frame(ed[["cohorte_id", "edad"]])).to_numpy()
    return ed[["lam", "long_block_m"]]


def pct_sobre(d, umbral):
    return 100 * d.long_block_m[d.lam >= umbral].sum() / d.long_block_m.sum()


dist = {(curva, a): lambda_red("AP", arch, a) for curva, arch in [("base", "lambda_age.csv"), ("alto", "lambda_age_escenario_alto.csv")]
        for a in ANIOS_REF}
media_2025 = np.average(dist[("base", C.ANIO_BASE)].lam, weights=dist[("base", C.ANIO_BASE)].long_block_m)
filas = [{"fuente_k": "AWWA (2001): umbral técnico, no económico", "k_m": np.nan, "r": np.nan, "lambda_umbral_km": 0.125}]
filas += [{"fuente_k": f, "k_m": k, "r": r, "lambda_umbral_km": 1000 * np.log1p(r) / k} for f, k in K_REF for r in R_REF]
t6 = pd.DataFrame(filas)
t6["veces_media_red_2025"] = t6.lambda_umbral_km / media_2025
for (curva, a), d in dist.items():
    if curva == "base" or a == ANIOS_REF[-1]:
        t6[f"pct_km_AP_sobre_umbral_{a}_{curva}"] = [pct_sobre(d, u) for u in t6.lambda_umbral_km]
guardar(t6.round(3), "T7_6_umbral_referencia.csv")
print(f"Tasa media de la red AP {C.ANIO_BASE}: {media_2025:.3f} fallas/km/año")
print(t6.round(2).to_string(index=False))

fig, ax = plt.subplots(figsize=(6.2, 3.2))
tonos = {ANIOS_REF[0]: "#9ecae1", ANIOS_REF[1]: "#4292c6", ANIOS_REF[2]: "#08519c"}
for a in ANIOS_REF:
    d = dist[("base", a)].sort_values("lam")
    ax.plot(d.lam, 100 * d.long_block_m.cumsum() / d.long_block_m.sum(), color=tonos[a], lw=1.6, label=str(a))
marcas = [(0.125, "AWWA 0,125"), (1000 * np.log1p(0.03) / 28.0, "k=28 m, r=3 %"),
          (1000 * np.log1p(C.COSTO_CAPITAL_INTERNACIONAL) / 16.0, "k=16 m, r=4,2 %"),
          (1000 * np.log1p(C.R_DESCUENTO) / 7.0, "k=7 m, r=7 %")]
for u, txt in marcas:
    ax.axvline(u, color="grey", lw=0.8, ls="--")
    if u < 0.2:   # la etiqueta del umbral AWWA va a la izquierda de su línea, donde no hay curvas
        ax.text(u / 1.06, 97, txt, rotation=90, fontsize=6.5, color="dimgrey", va="top", ha="right")
    else:
        ax.text(u * 1.05, 4, txt, rotation=90, fontsize=6.5, color="dimgrey", va="bottom")
ax.set_xscale("log")
ax.set_xlabel("Tasa de fallas esperada de la cohorte (fallas/km/año)")
ax.set_ylabel("% acumulado del largo de la red AP")
ax.set_ylim(0, 100)
ax.legend(title="Año (sin reponer)", frameon=False, fontsize=7, title_fontsize=7, loc="center right")
fig.savefig(OUT / "F7_3_umbral_referencia.png")
print("F7_3 en", OUT)
