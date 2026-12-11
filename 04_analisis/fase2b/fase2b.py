"""Fase 2b — Comparación: tratamiento de años dudosos (excluir vs covariable) y ventana de AS (2017 vs 2021)."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib, os
matplotlib.use("Agg")
import matplotlib.pyplot as plt

C = str(C.RES_ANALISIS / "fase2b/corridas/") + "/"
OUT = str(C.RES_ANALISIS / "fase2b/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
NOMBRE = {"AGUAS ANDINAS": "Aguas Andinas", "AGUAS DEL VALLE": "Aguas del Valle", "ESSBIO": "Essbio", "ESVAL": "Esval", "SURALIS": "Suralis"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")
leer = lambda c, r, a: pd.read_csv(f"{C}{c}/{r}/{a}")

VARIANTES = [("AP", "AP_excluir", "Excluir del ajuste", "2017–2024"),
             ("AP", "AP_covariable", "Marca por material", "2017–2024"),
             ("AS", "AS_excluir_2017", "Excluir del ajuste", "2017–2024"),
             ("AS", "AS_covariable_2017", "Marca por material", "2017–2024"),
             ("AS", "AS_excluir_2021", "Excluir del ajuste", "2021–2024"),
             ("AS", "AS_covariable_2021", "Marca por material", "2021–2024")]

filas, pend, cal_d = [], [], []
for red, corr, trat, vent in VARIANTES:
    if not os.path.exists(f"{C}{corr}/{red}/benchmark.csv"): continue
    m = leer(corr, red, "metricas_validacion.csv").set_index("modelo").loc["nb"]
    b = leer(corr, red, "bitacora_muestra.csv")
    ce = leer(corr, red, "calibracion_empresa.csv").set_index("empresa").obs_pred
    cd = leer(corr, red, "calibracion_empresa_dudoso.csv")
    pl = leer(corr, red, "plausibilidad_lambda.csv")
    pl_est = pl[(pl.material_grupo == "TOTAL") & pl.modelo.str.contains("estimada")].iloc[0]
    aj = leer(corr, red, "metricas_ajuste.csv").set_index("modelo").loc["nb"]
    d_obs, d_pred = cd.loc[cd.anio_dudoso, "fallas_obs"].sum(), cd.loc[cd.anio_dudoso, "fallas_pred"].sum()
    fila = {"red": red, "tratamiento_anio_dudoso": trat, "ventana_entrenamiento": vent,
            "fallas_entrenamiento": int(b.fallas.iloc[-1]), "theta": aj.theta,
            "devianza_2025": m.devianza_media, "obs_pred_2025": m.obs_pred, "captura_top10_pct": 100 * m.captura_top10,
            "obs_pred_tubos_dudosos": d_obs / d_pred if d_pred else np.nan,
            "obs_pred_empresa_min": ce.min(), "empresa_min": NOMBRE[ce.idxmin()],
            "obs_pred_empresa_max": ce.max(), "empresa_max": NOMBRE[ce.idxmax()],
            "mult_lambda_30_anios": pl_est.mult_horizonte_mediana, "pct_km_lambda_plana": pl_est.pct_km_plana_en_extrap}
    filas.append(fila)
    pe = leer(corr, red, "pendientes_por_material.csv"); pe["red"] = red; pe["tratamiento"] = trat; pe["ventana"] = vent; pend.append(pe)
    cd["red"] = red; cd["tratamiento"] = trat; cd["ventana"] = vent; cal_d.append(cd)

t1 = pd.DataFrame(filas).round(3); guardar(t1, "T2b_1_comparacion_variantes.csv")
t2 = pd.concat(pend)
t2["pendiente_ic95"] = t2.apply(lambda r: f"{r.cambio_pct_por_anio:+.2f} [{r.ic95_inf_pct:.2f}; {r.ic95_sup_pct:.2f}]", axis=1)
t2w = t2.pivot_table(index=["red", "material_grupo"], columns=["tratamiento", "ventana"], values="pendiente_ic95", aggfunc="first")
t2w.columns = [f"{a} | {b}" for a, b in t2w.columns]; t2w = t2w.reset_index()
guardar(t2w, "T2b_2_pendientes_por_variante.csv")
t3 = pd.concat(cal_d).round(3); guardar(t3, "T2b_3_calibracion_empresa_dudoso.csv")

# Figura: pendiente por material y variante, con IC95%
for red, fid in [("AP", "F2b_1"), ("AS", "F2b_2")]:
    s = t2[t2.red == red]
    vars_ = s[["tratamiento", "ventana"]].drop_duplicates().values.tolist()
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    n = len(vars_)
    if n == 0: plt.close(fig); continue
    w = 0.8 / n
    marcadores = ["o", "s", "^", "D"]
    for j, (tr, ve) in enumerate(vars_):
        x = s[(s.tratamiento == tr) & (s.ventana == ve)].set_index("material_grupo").loc[MAT[red]]
        pos = np.arange(len(MAT[red])) + (j - (n - 1) / 2) * w
        ax.errorbar(pos, x.cambio_pct_por_anio, yerr=[x.cambio_pct_por_anio - x.ic95_inf_pct, x.ic95_sup_pct - x.cambio_pct_por_anio],
                    fmt=marcadores[j], ms=4.5, capsize=2.5, lw=1, label=f"{tr}, {ve}")
    ax.axhline(0, color="grey", lw=0.6); ax.axhline(0.87, color="black", lw=0.8, ls=":")
    ax.text(len(MAT[red]) - 0.45, 0.87, " piso 0,87%\n (Snider, 2021)", fontsize=7, va="center")
    ax.set_xticks(range(len(MAT[red]))); ax.set_xticklabels([m.replace(" ", "\n", 1) for m in MAT[red]])
    ax.set_ylabel("Cambio de la tasa por año de edad (%)"); ax.set_xlim(-0.6, len(MAT[red]) + 0.4)
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_pendientes_por_variante_{red}.png", dpi=220); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(t1.T.to_string()); print(t2w.to_string()); print(t3[t3.empresa == "SURALIS"].to_string())

# ---------------------------------------------- T2b_4 calibración por empresa y material, T2b_5 peso de los dudosos
cal = []
for red, corr, trat, vent in VARIANTES:
    for arch, col in [("calibracion_empresa.csv", "empresa"), ("calibracion_material.csv", "material_grupo")]:
        x = leer(corr, red, arch).rename(columns={col: "grupo"}); x["nivel"] = col.split("_")[0]
        x["variante"] = f"{trat} | {vent}"; x["red"] = red; cal.append(x[["red", "nivel", "grupo", "variante", "obs_pred"]])
cal = pd.concat(cal); cal["grupo"] = cal.grupo.replace(NOMBRE)
t4 = cal.pivot_table(index=["red", "nivel", "grupo"], columns="variante", values="obs_pred", aggfunc="first").round(3).reset_index()
guardar(t4, "T2b_4_obs_pred_empresa_material_por_variante.csv")
t5 = []
for red, corr in [("AP", "AP_excluir"), ("AS", "AS_excluir_2017")]:
    cd = leer(corr, red, "calibracion_empresa_dudoso.csv")
    g = cd.groupby("empresa").apply(lambda s: pd.Series({"km_red": s.km.sum(), "km_dudoso": s.loc[s.anio_dudoso, "km"].sum(),
        "fallas_2025": s.fallas_obs.sum(), "fallas_2025_dudoso": s.loc[s.anio_dudoso, "fallas_obs"].sum()}), include_groups=False).reset_index()
    g["pct_km_dudoso"] = 100 * g.km_dudoso / g.km_red; g["pct_fallas_dudoso"] = 100 * g.fallas_2025_dudoso / g.fallas_2025
    g["empresa"] = g.empresa.replace(NOMBRE); g.insert(0, "red", red); t5.append(g)
t5 = pd.concat(t5).round(1); guardar(t5, "T2b_5_peso_tubos_dudosos_2025.csv")

# F2b_3 / F2b_4: obs/pred por empresa y variante
for red, fid in [("AP", "F2b_3"), ("AS", "F2b_4")]:
    s = t4[(t4.red == red) & (t4.nivel == "empresa")].set_index("grupo").drop(columns=["red", "nivel"]).dropna(axis=1, how="all")
    fig, ax = plt.subplots(figsize=(6.4, 4.0)); n = s.shape[1]; w = 0.8 / n
    for j, v in enumerate(s.columns):
        ax.bar(np.arange(len(s)) + (j - (n - 1) / 2) * w, s[v], width=w, label=v.replace(" | ", ", "))
    ax.axhline(1, color="black", lw=0.8)
    ax.set_xticks(range(len(s))); ax.set_xticklabels(s.index); ax.set_ylabel("Fallas observadas / predichas, 2025")
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_obs_pred_empresa_{red}.png", dpi=220); plt.close(fig)
print(t4.to_string()); print(t5.to_string())
