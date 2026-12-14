"""Fase 5 — Proyección sin reposición con los insumos del LCC (escenarios de curva y de edad de los dudosos)."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
# Insumos: los que arma fase5_exportar.R (después de las corridas largas de las fases 2c y 4). Si no están, uso los de la
# predicción final (resultados/prediccion o su respaldo en datos/respaldo_prediccion), que son la misma curva.
I = C.RES_ANALISIS / "fase5/insumos_lcc"
I = str(I if (I / "AP" / "lambda_age.csv").exists() else C.insumos("base")) + "/"
OUT = str(C.RES_ANALISIS / "fase5/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
ESC = {("base", "imputada"): ("Base: curva acotada, edad imputada", "#1f4e79", "-"),
       ("alto", "imputada"): ("Curva sin acotar, edad imputada", "#c55a11", "-"),
       ("base", "nominal"): ("Curva acotada, edad nominal", "#1f4e79", ":"),
       ("alto", "nominal"): ("Curva sin acotar, edad nominal", "#c55a11", ":")}
filas = []
for r in ["AP", "AS"]:
    lam = {"base": pd.read_csv(I + f"{r}/lambda_age.csv"), "alto": pd.read_csv(I + f"{r}/lambda_age_escenario_alto.csv")}
    ei = {"imputada": pd.read_csv(I + f"{r}/edad_inicial.csv"), "nominal": pd.read_csv(I + f"{r}/edad_inicial_nominal.csv")}
    for (l, e) in ESC:
        L = lam[l].set_index(["cohorte_id", "edad"]).lambda_per_m; b = ei[e][ei[e].long_block_m > 0]
        for t in range(31):
            idx = list(zip(b.cohorte_id, np.minimum(b.edad + t, 200)))
            filas.append({"red": r, "curva": l, "edad_dudosos": e, "anio": t, "fallas_esperadas": float((b.long_block_m.values * L.loc[idx].values).sum())})
p = pd.DataFrame(filas); p["indice_vs_hoy"] = p.fallas_esperadas / p.groupby(["red", "curva", "edad_dudosos"]).fallas_esperadas.transform("first")
p.round(4).to_csv(OUT + "T5_3_proyeccion_sin_reposicion_escenarios.csv", index=False, encoding="utf-8-sig")
res = p[p.anio.isin([0, 10, 20, 30])].pivot_table(index=["red", "curva", "edad_dudosos"], columns="anio", values="fallas_esperadas").round(0)
res["mult_30"] = (res[30] / res[0]).round(3); res.reset_index().to_csv(OUT + "T5_4_resumen_escenarios_30_anios.csv", index=False, encoding="utf-8-sig")
print(res)
fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.2))
for ax, r in zip(axs, ["AP", "AS"]):
    for (l, e), (lab, c, ls) in ESC.items():
        s = p[(p.red == r) & (p.curva == l) & (p.edad_dudosos == e)]
        ax.plot(2025 + s.anio, s.fallas_esperadas / 1000, color=c, ls=ls, lw=1.5, label=lab)
    ax.set_title("Agua potable" if r == "AP" else "Alcantarillado (obstrucciones)", fontsize=8.5, loc="left")
    ax.set_xlabel("Año"); ax.set_ylim(bottom=0)
axs[0].set_ylabel("Fallas esperadas al año (miles)")
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=7.5)
fig.tight_layout(rect=(0, 0.15, 1, 1)); fig.savefig(OUT + "F5_1_proyeccion_sin_reposicion.png", dpi=220); plt.close(fig)

# Sensibilidad por empresa: edad imputada vs nominal de los tubos dudosos (curva base)
f = []
for r in ["AP", "AS"]:
    L = pd.read_csv(I + f"{r}/lambda_age.csv").set_index(["cohorte_id", "edad"]).lambda_per_m
    ci = pd.read_csv(I + f"{r}/cohortes_info.csv")[["cohorte_id", "empresa"]]
    for e in ["imputada", "nominal"]:
        b = pd.read_csv(I + f"{r}/edad_inicial{'' if e == 'imputada' else '_nominal'}.csv").query("long_block_m > 0").merge(ci, on="cohorte_id")
        for t in [0, 30]:
            b[f"f{t}"] = b.long_block_m.values * L.loc[list(zip(b.cohorte_id, np.minimum(b.edad + t, 200)))].values
        g = b.groupby("empresa")[["f0", "f30"]].sum().reset_index().assign(red=r, edad_dudosos=e); f.append(g)
f = pd.concat(f).pivot_table(index=["red", "empresa"], columns="edad_dudosos", values=["f0", "f30"])
f.columns = [f"{a}_{b}" for a, b in f.columns]; f = f.reset_index()
f["mult30_imputada"] = f.f30_imputada / f.f0_imputada; f["mult30_nominal"] = f.f30_nominal / f.f0_nominal
f["dif_fallas_30_pct"] = 100 * (f.f30_imputada / f.f30_nominal - 1)
f.round(3).to_csv(OUT + "T5_5_sensibilidad_edad_dudosos_empresa.csv", index=False, encoding="utf-8-sig"); print(f.round(3).to_string())
