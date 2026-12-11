"""Fase 6.1 — Tablas y figura de la versión final reproducida con 01_prediccion_fallas/correr_prediccion.sh (resultados/prediccion)."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = str(C.RES_PRED) + "/"; OUT = str(C.RES_ANALISIS / "fase6/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")

# T6_1 coeficientes (IRR e IC95% robusto por tubo), sin los efectos empresa × año
co = []
for r in ["AP", "AS"]:
    for f, mod in [("coeficientes_nb.csv", "Binomial negativa (cohortes)"), ("coeficientes_nb_historial.csv", "Binomial negativa táctica")]:
        c = pd.read_csv(f"{R}nb/{r}/{f}"); c = c[~c.termino.str.startswith("empresa_anio")]
        c["razon_se_robusto_modelo"] = c.error_std / c.error_std_modelo
        co.append(c.assign(red=r, modelo=mod))
co = pd.concat(co)[["red", "modelo", "termino", "estimador", "error_std", "error_std_modelo", "razon_se_robusto_modelo", "p_valor", "irr", "irr_ic95_inf", "irr_ic95_sup"]]
guardar(co.round(5), "T6_1_coeficientes_nb_irr.csv")

# T6_2 pendientes de edad y elasticidad al diámetro por material
pe = []
for r in ["AP", "AS"]:
    x = pd.read_csv(f"{R}nb/{r}/pendientes_por_material.csv").assign(red=r)
    x["elasticidad_diam_ic95_inf"] = x.beta_log_diam - 1.96 * x.se_log_diam
    x["elasticidad_diam_ic95_sup"] = x.beta_log_diam + 1.96 * x.se_log_diam
    x["usa_piso_lcc"] = x.beta_edad < np.log(1.0087)
    pe.append(x)
pe = pd.concat(pe); guardar(pe.round(4), "T6_2_pendientes_edad_elasticidad_diametro.csv")

# F6_1 y F6_2: λ(edad) por material dentro del rango observado (nivel Aguas Andinas 2024, diámetro de referencia)
for r, fid in [("AP", "F6_1"), ("AS", "F6_2")]:
    cv = pd.read_csv(f"{R}nb/{r}/curva_edad_material.csv")
    ro = pd.read_csv(f"{R}nb/{r}/rango_edad_observado.csv").set_index("material_grupo")
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for m in MAT[r]:
        s = cv[(cv.material_grupo == m) & cv.edad.between(ro.loc[m, "edad_min_obs"], ro.loc[m, "edad_max_obs"])]
        ax.plot(s.edad, s.fallas_km, lw=1.8, label=m)
    ax.set_xlabel("Edad del tubo (años)"); ax.set_ylabel("Fallas esperadas por km-año"); ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=7.5)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_lambda_edad_rango_observado_{r}.png", dpi=220); plt.close(fig)
pd.set_option("display.width", 250); print(pe.round(3).to_string())
