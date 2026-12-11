"""Fase 3 — Tablas y figuras de los modelos de supervivencia (Weibull PH y RSF)."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib, os, sys
matplotlib.use("Agg")
import matplotlib.pyplot as plt

F = sys.argv[1] if len(sys.argv) > 1 else str(C.RES_ANALISIS / "fase3/corridas/") + "/"
N = str(C.RES_ANALISIS / "fase2c/corridas/") + "/"
OUT = str(C.RES_ANALISIS / "fase3/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
REDES = [r for r in ["AP", "AS"] if os.path.exists(f"{F}{r}/predicciones_2025.csv.gz")]
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")
junta = lambda a: pd.concat([pd.read_csv(f"{F}{r}/{a}").assign(red=r) for r in REDES])

# T3_1 estados y fallas repetidas en el año
t1 = junta("resumen_estados.csv"); guardar(t1, "T3_1_resumen_estados_tubos_virtuales.csv")

# T3_2 forma Weibull
t2 = junta("weibull_forma.csv").round(3); guardar(t2, "T3_2_forma_weibull.csv")

# T3_3 coeficientes (sin empresa-año), razón de riesgos e IC95% robusto
c = junta("weibull_coeficientes.csv"); c = c[c.termino != "(Intercept)"].copy()
c["razon_riesgo"] = np.exp(c.estimador)
c["rr_ic95_inf"] = np.exp(c.estimador - 1.96 * c.error_std); c["rr_ic95_sup"] = np.exp(c.estimador + 1.96 * c.error_std)
c["razon_se_robusto_modelo"] = c.error_std / c.error_std_modelo
guardar(c.round(4), "T3_3_coeficientes_weibull.csv")

# T3_4 RSF: submuestra, costo, importancia
rs = []
for r in REDES:
    s = pd.read_csv(f"{F}{r}/rsf_submuestra.csv").iloc[0]; k = pd.read_csv(f"{F}{r}/costo_ajuste.csv")
    imp = pd.read_csv(f"{F}{r}/rsf_importancia.csv")
    rs.append({"red": r, "episodios": s.episodios, "submuestra": s.submuestra, "fraccion_pct": 100 * s.fraccion,
               "eventos_submuestra": s.eventos_sub, "min_weibull": k.minutos[0], "min_rsf": k.minutos[1],
               "c_index_oob_ranger": k.c_index_oob[1],
               "importancia_orden": " > ".join(imp.variable)})
guardar(pd.DataFrame(rs).round(3), "T3_4_rsf_submuestra_costo_importancia.csv")
guardar(junta("rsf_importancia.csv").round(4), "T3_4b_rsf_importancia.csv")

# T3_5 control rápido 2025: tramo-año con falla observados vs P(>=1) predicha
t5 = []
for r in REDES:
    v = pd.read_csv(f"{F}{r}/predicciones_2025.csv.gz")
    g = v.groupby("material_grupo").agg(km=("longitud_m", lambda x: x.sum() / 1000), tramo_anio_con_falla=("y", "sum"),
        fallas=("n_fallas", "sum"), pred_weibull=("pred_weibull_p", "sum"), pred_rsf=("pred_rsf_p", "sum"),
        pct_filas_rsf_extrapola=("rsf_extrapola", lambda x: 100 * x.mean())).reset_index()
    tot = g.sum(numeric_only=True); tot["material_grupo"] = "TOTAL"; tot["pct_filas_rsf_extrapola"] = 100 * v.rsf_extrapola.mean()
    g = pd.concat([g, tot.to_frame().T]); g["obs_pred_weibull"] = g.tramo_anio_con_falla / g.pred_weibull
    g["obs_pred_rsf"] = g.tramo_anio_con_falla / g.pred_rsf; g.insert(0, "red", r); t5.append(g)
t5 = pd.concat(t5); guardar(t5.round(3), "T3_5_control_2025_probabilidad_falla.csv")

# Figuras: λ(edad) 0–100 por material, tres modelos (nivel Aguas Andinas 2024, diámetro mediano)
for r, fid in [("AP", "F3_1"), ("AS", "F3_2")]:
    if r not in REDES: continue
    w = pd.read_csv(f"{F}{r}/weibull_curva_edad.csv"); rf = pd.read_csv(f"{F}{r}/rsf_curva_edad.csv")
    ci = pd.read_csv(f"{N}{r}_final/{r}/cohortes_info.csv"); la = pd.read_csv(f"{N}{r}_final/{r}/lambda_age.csv")
    ro = pd.read_csv(f"{N}{r}_final/{r}/rango_edad_observado.csv").set_index("material_grupo")
    mats = MAT[r]; nc = 3 if len(mats) > 4 else 2; nr = int(np.ceil(len(mats) / nc))
    fig, axs = plt.subplots(nr, nc, figsize=(6.6, 2.3 * nr + 0.5), squeeze=False)
    for i, m in enumerate(mats):
        ax = axs[i // nc][i % nc]; d = w[w.material_grupo == m]
        cand = ci[(ci.empresa == "AGUAS ANDINAS") & (ci.material_grupo == m)]
        if not len(cand): cand = ci[(ci.empresa == "ESVAL") & (ci.material_grupo == m)]  # AA no tiene cemento comprimido
        if len(cand):
            coh = cand.iloc[(cand.diametro_mm - d.diametro_mm.iloc[0]).abs().argsort().iloc[0]]
            nb = la[(la.cohorte_id == coh.cohorte_id) & (la.edad <= 100)]
            ax.plot(nb.edad, nb.lambda_per_km, color="#1f4e79", lw=1.6, label="Binomial negativa")
        ax.plot(d.edad, d.lambda_km, color="#c55a11", lw=1.6, label="Weibull PH (estado 0)")
        s = rf[rf.material_grupo == m]; ax.plot(s.edad, s.lambda_km, color="#548235", lw=1.4, ls="--", label="Random Survival Forest")
        if m in ro.index: ax.axvspan(ro.loc[m, "edad_min_obs"], ro.loc[m, "edad_max_obs"], color="grey", alpha=0.12, lw=0)
        ax.set_title(m, fontsize=8.5, loc="left"); ax.set_ylim(bottom=0); ax.set_xlim(0, 100)
        if i % nc == 0: ax.set_ylabel("Fallas por km-año")
        if i // nc == nr - 1 or i + nc >= len(mats): ax.set_xlabel("Edad (años)")
    for j in range(len(mats), nr * nc): axs[j // nc][j % nc].axis("off")
    h, l = axs[0][0].get_legend_handles_labels()
    h.append(plt.Rectangle((0, 0), 1, 1, color="grey", alpha=0.12)); l.append("Rango de edad observado (p1–p99)")
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.09 if nr > 1 else 0.14, 1, 1)); fig.savefig(OUT + f"{fid}_lambda_edad_tres_modelos_{r}.png", dpi=220); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for t in [t1, t2, pd.DataFrame(rs), t5]: print(t.to_string())
print(c[["red", "material_grupo", "estado", "termino", "razon_riesgo", "rr_ic95_inf", "rr_ic95_sup", "razon_se_robusto_modelo"]].round(3).to_string())
