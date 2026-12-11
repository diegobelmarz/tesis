"""Fase 6.4 — Sensibilidad al piso de envejecimiento (0,5%, 0,87% y 1,4% anual), curvas base (acotada) y alta (solo piso)."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = str(C.RES_PRED) + "/"; OUT = str(C.RES_ANALISIS / "fase6/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
PISOS = {0.5: "insumos_lcc_piso0.5", 0.87: "insumos_lcc", 1.4: "insumos_lcc_piso1.4"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
filas = []
for r in ["AP", "AS"]:
    pe = pd.read_csv(f"{R}nb/{r}/pendientes_por_material.csv").set_index("material_grupo")
    ro = pd.read_csv(f"{R}nb/{r}/rango_edad_observado.csv").set_index("material_grupo")
    ci = pd.read_csv(f"{R}nb/{r}/cohortes_info.csv")[["cohorte_id", "material_grupo"]]
    b = pd.read_csv(f"{R}nb/{r}/edad_inicial.csv").query("long_block_m > 0").merge(ci, on="cohorte_id")
    km_mat = b.groupby("material_grupo").long_block_m.sum() / 1000
    tray = b.merge(pd.DataFrame({"t": range(1, 31)}), how="cross")
    tray["fuera"] = tray.edad + tray.t > tray.material_grupo.map(ro.edad_max_obs)
    pct_fuera = tray.groupby("material_grupo").apply(lambda x: 100 * x.long_block_m[x.fuera].sum() / x.long_block_m.sum())
    for piso, carpeta in PISOS.items():
        con_piso = [m for m in km_mat.index if pe.loc[m, "beta_edad"] < np.log(1 + piso / 100)]
        for curva, f in [("base (acotada)", "lambda_age.csv"), ("alta (solo piso)", "lambda_age_escenario_alto.csv")]:
            L = pd.read_csv(f"{R}{carpeta}/{r}/{f}").set_index(["cohorte_id", "edad"]).lambda_per_m
            for t in (0, 30):
                b[f"f{t}"] = b.long_block_m.values * L.loc[list(zip(b.cohorte_id, np.minimum(b.edad + t, 200)))].values
            g = b.groupby("material_grupo")[["f0", "f30"]].sum()
            g.loc["TOTAL"] = g.sum()
            for m, x in g.iterrows():
                km = km_mat.sum() if m == "TOTAL" else km_mat[m]
                filas.append({"red": r, "piso_pct": piso, "curva": curva, "material_grupo": m, "km": km,
                              "fallas_2025": x.f0, "fallas_2055": x.f30, "mult_30": x.f30 / x.f0,
                              "material_usa_piso_en_todo_el_rango": (m in con_piso) if m != "TOTAL" else None,
                              "pct_km_en_materiales_con_piso": 100 * km_mat[con_piso].sum() / km_mat.sum() if m == "TOTAL" else (100.0 if m in con_piso else 0.0),
                              "pct_km_anio_fuera_rango_observado": (100 * tray.long_block_m[tray.fuera].sum() / tray.long_block_m.sum()) if m == "TOTAL" else pct_fuera[m]})
t = pd.DataFrame(filas); t.round(4).to_csv(OUT + "T6_13_sensibilidad_piso.csv", index=False, encoding="utf-8-sig")
fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.0), sharey=True)
for ax, r in zip(axs, ["AP", "AS"]):
    for curva, col in [("base (acotada)", "#1f4e79"), ("alta (solo piso)", "#c55a11")]:
        s = t[(t.red == r) & (t.curva == curva) & (t.material_grupo == "TOTAL")]
        ax.plot(s.piso_pct, s.mult_30, marker="o", color=col, lw=1.6, label=f"Curva {curva}")
    ax.set_title("Agua potable" if r == "AP" else "Alcantarillado (obstrucciones)", fontsize=8.5, loc="left")
    ax.set_xlabel("Piso de crecimiento anual (%)"); ax.set_xticks(list(PISOS))
axs[0].set_ylabel("Multiplicador de fallas a 30 años")
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=7.5)
fig.tight_layout(rect=(0, 0.12, 1, 1)); fig.savefig(OUT + "F6_5_sensibilidad_piso.png", dpi=220); plt.close(fig)
pd.set_option("display.width", 250); print(t[t.material_grupo == "TOTAL"].round(3).to_string()); print(t[t.piso_pct == 0.87].round(3).to_string())
