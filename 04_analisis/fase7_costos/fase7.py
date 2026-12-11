"""
Fase 7 — Resultados del modelo de costos para el informe (objetivos específicos 3 y 4).

Tablas
  T7_1  valor presente por escenario, 5 empresas, AP + AS, horizontes 35/50/75, con y sin multas
  T7_2  valor presente por empresa y escenario (50 años, sin multas)
  T7_3  costo de equilibrio: cuánto tendría que costar una falla para que lo óptimo fuera reponer como hoy o al 1,33 %
  T7_4  criterios de colapso por empresa (escenario inercial)
  T7_5  sensibilidad al piso de crecimiento (curvas 0,5 %, 0,87 %, 1,4 % y alta): fallas, VP y costo de equilibrio
Figuras
  F7_1  tasa de reposición óptima según la razón de costos k (con el k actual y las tasas de referencia)
  F7_2  ROA proyectado por empresa: inercial, tarifario y sin reposición, con los umbrales B1 y B2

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
