"""Fase 6.1–6.3 — Benchmark con la versión final reproducida + XGBoost; coincidencia con Fase 4/5; plausibilidad separada."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import numpy as np, pandas as pd, matplotlib, subprocess
from scipy.stats import rankdata
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = str(C.RES_PRED) + "/"; F = str(C.RES_ANALISIS) + "/"; OUT = F + "fase6/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
PISO = 0.0087
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")

def auc(y, s):
    r = rankdata(s); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
def captura(d, score, obj, frac=0.10):
    o = d.assign(_r=d[score] / d.longitud_m).sort_values("_r", ascending=False)
    sel = o.longitud_m.cumsum() <= frac * o.longitud_m.sum()
    return 100 * o.loc[sel, obj].sum() / o[obj].sum()
def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
def dev_poisson(y, mu):
    mu = np.maximum(mu, 1e-12); t = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0)
    return np.mean(2 * (t - (y - mu)))

# ------------------------------------------------------------------ unión de predicciones 2025
BIN = {"Binomial negativa": "pb_nb", "Binomial negativa táctica": "pb_nbh", "Weibull PH": "p_weibull",
       "Random Survival Forest": "p_rsf", "XGBoost cohortes": "pb_xa", "XGBoost táctico": "pb_xb"}
CNT = {"Binomial negativa": "pred_nb", "Binomial negativa táctica": "pred_nb_historial",
       "XGBoost cohortes": "mu_xgb_cohortes", "XGBoost táctico": "mu_xgb_tactico"}
datos = {}
for r in ["AP", "AS"]:
    th = pd.read_csv(f"{R}nb/{r}/metricas_ajuste.csv").set_index("modelo").theta
    th_nb, th_h = th["nb"], th[[i for i in th.index if i.startswith("nb_historial")][0]]
    nb = pd.read_csv(f"{R}nb/{r}/predicciones_validacion_nb.csv.gz")
    w = pd.read_csv(f"{R}supervivencia/{r}/predicciones_2025.csv.gz")
    rsf = pd.read_csv(f"{F}fase3/corridas/{r}/predicciones_2025.csv.gz", usecols=["id", "empresa", "pred_rsf_p"]) \
            .merge(pd.read_csv(f"{F}fase4/mapa_id_{r}.csv.gz", dtype={"ID_Tramo": str, "orden_generacion": str}), on=["id", "empresa"])
    rsf["id_tubo"] = rsf.empresa + "|" + rsf.ID_Tramo + "|" + rsf.orden_generacion
    xg = pd.read_csv(f"{OUT}xgb/{r}/xgb_predicciones_2025.csv.gz", usecols=["id_tubo", "mu_xgb_cohortes", "mu_xgb_tactico"])
    d = w.drop(columns=["id", "pred_rsf_p", "rsf_extrapola"]).merge(nb.drop(columns="anio").rename(columns={"n_fallas": "n_nb"}), on="id_tubo") \
         .merge(rsf[["id_tubo", "pred_rsf_p"]], on="id_tubo", how="left").merge(xg, on="id_tubo")
    assert len(d) == len(w) == len(nb) == len(xg) and (d.n_fallas == d.n_nb).all(), f"{r}: llaves no calzan"
    d["p_weibull"], d["p_rsf"] = d.pred_weibull_p, d.pred_rsf_p
    d["pb_nb"] = 1 - (th_nb / (th_nb + d.pred_nb)) ** th_nb; d["pb_nbh"] = 1 - (th_h / (th_h + d.pred_nb_historial)) ** th_h
    d["pb_xa"] = 1 - np.exp(-d.mu_xgb_cohortes); d["pb_xb"] = 1 - np.exp(-d.mu_xgb_tactico)
    datos[r] = d

tb, tc, te = [], [], []
for r, d in datos.items():
    for m, c in BIN.items():
        tb.append({"red": r, "modelo": m, "tramo_anio_con_falla": int(d.y.sum()), "pred": d[c].sum(), "obs_pred": d.y.sum() / d[c].sum(),
                   "logloss_x1000": 1000 * logloss(d.y.values, d[c].values), "brier_x1000": 1000 * np.mean((d.y - d[c]) ** 2),
                   "auc_indice_c": auc(d.y.values, d[c].values), "captura_top10_km_pct": captura(d, c, "y")})
        for g in ["empresa", "material_grupo"]:
            a = d.groupby(g).agg(obs=("y", "sum"), pred=(c, "sum")).reset_index().rename(columns={g: "grupo"})
            te.append(a.assign(red=r, modelo=m, nivel=g, objetivo="al menos una falla", obs_pred=a.obs / a.pred))
    for m, c in CNT.items():
        tc.append({"red": r, "modelo": m, "fallas_obs": int(d.n_fallas.sum()), "fallas_pred": d[c].sum(), "obs_pred": d.n_fallas.sum() / d[c].sum(),
                   "devianza_poisson_media": dev_poisson(d.n_fallas.values, d[c].values), "mae": np.mean(np.abs(d.n_fallas - d[c])),
                   "captura_top10_km_pct": captura(d, c, "n_fallas")})
        for g in ["empresa", "material_grupo"]:
            a = d.groupby(g).agg(obs=("n_fallas", "sum"), pred=(c, "sum")).reset_index().rename(columns={g: "grupo"})
            te.append(a.assign(red=r, modelo=m, nivel=g, objetivo="número de fallas", obs_pred=a.obs / a.pred))
tb, tc, te = pd.DataFrame(tb), pd.DataFrame(tc), pd.concat(te)
guardar(tb.round(4), "T6_4_benchmark_probabilidad_falla.csv"); guardar(tc.round(4), "T6_5_benchmark_numero_fallas.csv")
guardar(te.pivot_table(index=["red", "objetivo", "nivel", "grupo"], columns="modelo", values="obs_pred").round(3).reset_index(),
        "T6_6_obs_pred_empresa_material.csv")

# ------------------------------------------------------------------ coincidencia con Fase 4 y Fase 5
t41 = pd.read_csv(F + "fase4/T4_1_benchmark_probabilidad_falla.csv"); t42 = pd.read_csv(F + "fase4/T4_2_benchmark_numero_fallas.csv")
coin = []
for _, x in t41[t41.modelo != "Random Survival Forest"].iterrows():
    n = tb[(tb.red == x.red) & (tb.modelo == x.modelo)].iloc[0]
    for k in ["obs_pred", "auc_indice_c", "captura_top10_km_pct", "logloss_x1000"]:
        coin.append({"red": x.red, "modelo": x.modelo, "objetivo": "al menos una falla", "cifra": k, "fase4": x[k], "version_final": n[k]})
for _, x in t42[t42.modelo.str.startswith("Binomial")].iterrows():
    n = tc[(tc.red == x.red) & (tc.modelo == x.modelo)].iloc[0]
    for k in ["obs_pred", "captura_top10_km_pct", "devianza_poisson_media"]:
        coin.append({"red": x.red, "modelo": x.modelo, "objetivo": "número de fallas", "cifra": k, "fase4": x[k], "version_final": n[k]})
# T5_4: multiplicador a 30 años con los insumos regenerados
t54 = pd.read_csv(F + "fase5/T5_4_resumen_escenarios_30_anios.csv")
def proyectar(dir_ins, r, curva, edad):
    L = pd.read_csv(f"{dir_ins}/{r}/{'lambda_age.csv' if curva == 'base' else 'lambda_age_escenario_alto.csv'}").set_index(["cohorte_id", "edad"]).lambda_per_m
    b = pd.read_csv(f"{dir_ins}/{r}/{'edad_inicial.csv' if edad == 'imputada' else 'edad_inicial_nominal.csv'}").query("long_block_m > 0")
    return [float((b.long_block_m.values * L.loc[list(zip(b.cohorte_id, np.minimum(b.edad + t, 200)))].values).sum()) for t in range(31)]
for _, x in t54.iterrows():
    s = proyectar(R + "insumos_lcc", x.red, x.curva, x.edad_dudosos)
    coin.append({"red": x.red, "modelo": f"LCC {x.curva} / edad {x.edad_dudosos}", "objetivo": "proyección sin reposición",
                 "cifra": "mult_30", "fase4": x.mult_30, "version_final": s[30] / s[0]})
    coin.append({"red": x.red, "modelo": f"LCC {x.curva} / edad {x.edad_dudosos}", "objetivo": "proyección sin reposición",
                 "cifra": "fallas_2025", "fase4": x["0"], "version_final": s[0]})
coin = pd.DataFrame(coin); coin["diferencia"] = coin.version_final - coin.fase4
coin["coincide"] = np.isclose(coin.version_final, coin.fase4, rtol=1e-3, atol=5e-4)
guardar(coin.round(4), "T6_3_coincidencia_version_final.csv")

# ------------------------------------------------------------------ bootstrap: XGBoost táctico contra Weibull y NB táctica
rng = np.random.default_rng(2025); bs_rows = []
for r, d in datos.items():
    d = d[["y", "n_fallas", "longitud_m", "pb_xb", "p_weibull", "pb_nbh", "mu_xgb_tactico", "pred_nb_historial"]].reset_index(drop=True)
    def met(x):
        out = {}
        for nom, c in [("Weibull PH", "p_weibull"), ("Binomial negativa táctica", "pb_nbh")]:
            out[f"dif_auc vs {nom}"] = auc(x.y.values, x.pb_xb.values) - auc(x.y.values, x[c].values)
            out[f"dif_captura_tramos_pp vs {nom}"] = captura(x, "pb_xb", "y") - captura(x, c, "y")
            out[f"dif_logloss_x1000 vs {nom}"] = 1000 * (logloss(x.y.values, x.pb_xb.values) - logloss(x.y.values, x[c].values))
        out["dif_captura_fallas_pp vs Binomial negativa táctica"] = captura(x, "mu_xgb_tactico", "n_fallas") - captura(x, "pred_nb_historial", "n_fallas")
        return out
    est = met(d); bs = pd.DataFrame([met(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(200)])
    for k, v in est.items():
        bs_rows.append({"red": r, "diferencia": k, "estimado": v, "ic95_inf": bs[k].quantile(0.025), "ic95_sup": bs[k].quantile(0.975)})
guardar(pd.DataFrame(bs_rows).round(4), "T6_7_bootstrap_xgboost_tactico.csv")

# ------------------------------------------------------------------ 6.3 plausibilidad separada: forma válida y crecimiento fuera de rango
def k_weib(r):
    f = pd.read_csv(f"{R}supervivencia/{r}/weibull_forma.csv"); f = f[f.estado.astype(str) == "0"]; return dict(zip(f.material_grupo, f.k))
filas, curvas = [], {}
for r in ["AP", "AS"]:
    ro = pd.read_csv(f"{R}nb/{r}/rango_edad_observado.csv").set_index("material_grupo")
    ci = pd.read_csv(f"{R}nb/{r}/cohortes_info.csv")
    la = pd.read_csv(f"{R}nb/{r}/lambda_age.csv"); lp = pd.read_csv(f"{R}insumos_lcc/{r}/lambda_age_escenario_alto.csv")
    lb = pd.read_csv(f"{R}insumos_lcc/{r}/lambda_age.csv"); lx = pd.read_csv(f"{OUT}xgb/{r}/xgb_lambda_age.csv")
    w = pd.read_csv(f"{R}supervivencia/{r}/weibull_curva_edad.csv"); rf = pd.read_csv(f"{F}fase3/corridas/{r}/rsf_curva_edad.csv")
    for m in MAT[r]:
        a_max = int(ro.loc[m, "edad_max_obs"]); e = np.arange(101)
        cand = ci[(ci.empresa == "AGUAS ANDINAS") & (ci.material_grupo == m)]
        if not len(cand): cand = ci[(ci.empresa == "ESVAL") & (ci.material_grupo == m)]
        coh = cand.sort_values("long_total_m", ascending=False).iloc[0].cohorte_id
        cur = lambda t: t[t.cohorte_id == coh].set_index("edad").lambda_per_km.reindex(e).values
        cv = {"Binomial negativa (sin ajustes)": cur(la), "Binomial negativa con piso": cur(lp), "Binomial negativa con piso y acotada": cur(lb),
              "Weibull PH (estado 0)": w[w.material_grupo == m].set_index("edad").lambda_km.reindex(e).values,
              "Random Survival Forest": rf[rf.material_grupo == m].set_index("edad").lambda_km.reindex(e).values,
              "XGBoost cohortes": cur(lx)}
        curvas[(r, m)] = (e, cv, a_max, int(ro.loc[m, "edad_min_obs"]))
        for mod, v in cv.items():
            g = v[1:] / v[:-1] - 1; gf = (v[-1] / v[a_max]) ** (1 / (100 - a_max)) - 1
            forma = bool(v.min() > 0 and np.all(g >= -0.005))
            crece = bool(gf >= PISO - 1e-9)
            filas.append({"red": r, "material_grupo": m, "modelo": mod, "edad_max_obs": a_max,
                          "min_lambda_km": v.min(), "pct_anios_decrece_0_100": 100 * np.mean(g < -0.005),
                          "pct_anios_plano_fuera_rango": 100 * np.mean(np.abs(g[a_max:]) < 1e-6),
                          "crec_anual_fuera_rango_pct": 100 * gf, "forma_valida": forma, "crece_fuera_rango_sobre_piso": crece,
                          "pasa_ambos": forma and crece})
pl = pd.DataFrame(filas); guardar(pl.round(4), "T6_8_plausibilidad_separada.csv")

# evaluar_lambda.R sobre XGBoost cohortes (trayectoria real de la red a 30 años)
for r in ["AP", "AS"]:
    subprocess.run(["Rscript", "-e", f"""suppressPackageStartupMessages({{library(dplyr);library(readr)}}); source('"+str(C.ROOT / "01_prediccion_fallas" / "evaluar_lambda.R")+"')
      x <- evaluar_lambda(read_csv('{OUT}xgb/{r}/xgb_lambda_age.csv', show_col_types=FALSE), read_csv('{R}nb/{r}/cohortes_info.csv', show_col_types=FALSE),
                          read_csv('{R}nb/{r}/edad_inicial.csv', show_col_types=FALSE), read_csv('{R}nb/{r}/rango_edad_observado.csv', show_col_types=FALSE),
                          horizonte = 30, modelo = 'XGBoost cohortes')
      write_csv(x$resumen %>% mutate(red = '{r}'), '{OUT}xgb/{r}/xgb_evaluar_lambda.csv')"""], check=True, env={"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PATH": "/usr/bin:/usr/local/bin:/bin"})
ev = pd.concat([pd.read_csv(f"{OUT}xgb/{r}/xgb_evaluar_lambda.csv") for r in ["AP", "AS"]]); guardar(ev.round(4), "T6_9_evaluar_lambda_xgboost_cohortes.csv")

# % de los km-año de la trayectoria a 30 años fuera del rango de edad de entrenamiento (máximo visto por material)
fx = []
for r in ["AP", "AS"]:
    ci = pd.read_csv(f"{R}nb/{r}/cohortes_info.csv")[["cohorte_id", "material_grupo"]]
    b = pd.read_csv(f"{R}nb/{r}/edad_inicial.csv").query("long_block_m > 0").merge(ci, on="cohorte_id")
    rg = pd.read_csv(f"{OUT}xgb/{r}/xgb_rango_edad_entrenamiento.csv").set_index("material_grupo")
    t = b.merge(pd.DataFrame({"t": range(1, 31)}), how="cross"); t["edad_t"] = t.edad + t.t
    t["fuera_max"] = t.edad_t > t.material_grupo.map(rg.edad_max_train); t["fuera_p99"] = t.edad_t > t.material_grupo.map(rg.edad_p99_train)
    for m, x in list(t.groupby("material_grupo")) + [("TOTAL", t)]:
        fx.append({"red": r, "material_grupo": m, "edad_max_entrenamiento": rg.edad_max_train.get(m, np.nan),
                   "pct_km_anio_sobre_max_entrenamiento": 100 * x.long_block_m[x.fuera_max].sum() / x.long_block_m.sum(),
                   "pct_km_anio_sobre_p99_entrenamiento": 100 * x.long_block_m[x.fuera_p99].sum() / x.long_block_m.sum()})
guardar(pd.DataFrame(fx).round(2), "T6_10_xgboost_km_anio_fuera_rango.csv")

# síntesis
imp = pd.concat([pd.read_csv(f"{OUT}xgb/{r}/xgb_importancia.csv") for r in ["AP", "AS"]])
cost = pd.concat([pd.read_csv(f"{OUT}xgb/{r}/xgb_costo.csv") for r in ["AP", "AS"]])
mins = {("AP", "Weibull PH"): pd.read_csv(f"{R}supervivencia/AP/costo_ajuste.csv").minutos[0],
        ("AS", "Weibull PH"): pd.read_csv(f"{R}supervivencia/AS/costo_ajuste.csv").minutos[0],
        ("AP", "Random Survival Forest"): 79.8, ("AS", "Random Survival Forest"): 58.9}
for r in ["AP", "AS"]:
    for v, nom in [("cohortes", "XGBoost cohortes"), ("tactico", "XGBoost táctico")]:
        mins[(r, nom)] = float(cost[(cost.red == r) & (cost.variante == v)].minutos.iloc[0])
CURVA = {"Binomial negativa": "Binomial negativa con piso y acotada", "Weibull PH": "Weibull PH (estado 0)",
         "Random Survival Forest": "Random Survival Forest", "XGBoost cohortes": "XGBoost cohortes"}
sint = []
for r in ["AP", "AS"]:
    for m in BIN:
        b = tb[(tb.red == r) & (tb.modelo == m)].iloc[0]
        e = te[(te.red == r) & (te.modelo == m) & (te.nivel == "empresa") & (te.objetivo == "al menos una falla")]
        peor = e.iloc[np.argmax(np.abs(np.log(e.obs_pred)))]
        c = tc[(tc.red == r) & (tc.modelo == m)]
        p = pl[(pl.red == r) & (pl.modelo == CURVA.get(m, "-"))]
        sint.append({"red": r, "modelo": m, "auc_indice_c": b.auc_indice_c, "logloss_x1000": b.logloss_x1000, "captura_top10_km_pct": b.captura_top10_km_pct,
                     "obs_pred_prob": b.obs_pred, "obs_pred_fallas": c.obs_pred.iloc[0] if len(c) else np.nan,
                     "peor_empresa": f"{peor.grupo.title()} {peor.obs_pred:.2f}", "predice_numero_fallas": m in CNT,
                     "curva_por_cohorte": m in CURVA,
                     "materiales_forma_valida": f"{int(p.forma_valida.sum())} de {len(p)}" if len(p) else "no aplica",
                     "materiales_crece_fuera_sobre_piso": f"{int(p.crece_fuera_rango_sobre_piso.sum())} de {len(p)}" if len(p) else "no aplica",
                     "minutos_ajuste": mins.get((r, m), {"AP": 3.5, "AS": 1.5}[r] if m.startswith("Binomial") else np.nan)})
guardar(pd.DataFrame(sint).round(4), "T6_11_sintesis_benchmark.csv")
guardar(imp.round(4), "T6_12_xgboost_importancia.csv")

# figura: curvas λ(edad) de los modelos con curva por cohorte
for r, fid in [("AP", "F6_3"), ("AS", "F6_4")]:
    mats = MAT[r]; nc = 3 if len(mats) > 4 else 2; nr = int(np.ceil(len(mats) / nc))
    fig, axs = plt.subplots(nr, nc, figsize=(6.6, 2.3 * nr + 0.5), squeeze=False)
    EST = {"Binomial negativa con piso y acotada": ("#1f4e79", "-"), "Weibull PH (estado 0)": ("#c55a11", "-"),
           "Random Survival Forest": ("#548235", "--"), "XGBoost cohortes": ("#7030a0", "-")}
    for i, m in enumerate(mats):
        ax = axs[i // nc][i % nc]; e, cv, a_max, a_min = curvas[(r, m)]
        for mod, (col, ls) in EST.items(): ax.plot(e, cv[mod], color=col, ls=ls, lw=1.4, label=mod)
        ax.axvspan(a_min, a_max, color="grey", alpha=0.12, lw=0); ax.set_title(m, fontsize=8.5, loc="left"); ax.set_xlim(0, 100); ax.set_ylim(bottom=0)
        if i % nc == 0: ax.set_ylabel("Fallas por km-año")
        if i // nc == nr - 1 or i + nc >= len(mats): ax.set_xlabel("Edad (años)")
    for j in range(len(mats), nr * nc): axs[j // nc][j % nc].axis("off")
    h, l = axs[0][0].get_legend_handles_labels(); h.append(plt.Rectangle((0, 0), 1, 1, color="grey", alpha=0.12)); l.append("Rango de edad observado (p1–p99)")
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.11 if nr > 1 else 0.16, 1, 1)); fig.savefig(OUT + f"{fid}_lambda_edad_modelos_{r}.png", dpi=220); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for t in [tb, tc, coin[~coin.coincide], pd.DataFrame(sint), pl[pl.modelo == "XGBoost cohortes"], pd.DataFrame(fx)]: print(t.round(4).to_string(), "\n")
print("coinciden", int(coin.coincide.sum()), "de", len(coin))
