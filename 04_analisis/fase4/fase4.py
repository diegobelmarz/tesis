"""Fase 4 — Benchmark de modelos sobre la misma validación 2025 y acotamiento de λ(edad) para el LCC."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib, os, sys
from scipy.stats import rankdata
matplotlib.use("Agg")
import matplotlib.pyplot as plt

N = str(C.RES_ANALISIS / "fase2c/corridas/") + "/"; S = str(C.RES_ANALISIS / "fase3/corridas/") + "/"; OUT = str(C.RES_ANALISIS / "fase4/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
PISO = 0.0087           # Snider (2021): menor crecimiento anual documentado de la tasa de fallas
MODELOS = {"pred_nb": "Binomial negativa", "pred_nb_historial": "Binomial negativa táctica",
           "p_weibull": "Weibull PH", "p_rsf": "Random Survival Forest"}
COL = {"Binomial negativa": "#1f4e79", "Binomial negativa táctica": "#7fa7d1", "Weibull PH": "#c55a11", "Random Survival Forest": "#548235"}
REDES = sys.argv[1:] or ["AP", "AS"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")


def p_nb(mu, th):  # P(N >= 1) bajo NB2
    return 1 - (th / (th + mu)) ** th


def auc(y, s):  # = índice C de Harrell con horizonte de un año
    r = rankdata(s); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def captura(d, score, objetivo, frac=0.10):  # % del objetivo en el 10% de km con mayor riesgo por km
    o = d.assign(_r=d[score] / d.longitud_m).sort_values("_r", ascending=False)
    km = o.longitud_m.cumsum(); sel = km <= frac * o.longitud_m.sum()
    return 100 * o.loc[sel, objetivo].sum() / o[objetivo].sum()


def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def dev_poisson(y, mu):
    mu = np.maximum(mu, 1e-12); t = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0)
    return np.mean(2 * (t - (y - mu)))


# ------------------------------------------------------------------ datos de validación unidos
datos, t_bin, t_cnt, t_emp, t_mat, t_dec = {}, [], [], [], [], []
for r in REDES:
    th = pd.read_csv(f"{N}{r}_final/{r}/metricas_ajuste.csv").set_index("modelo").theta
    th_nb, th_h = th["nb"], th[[i for i in th.index if i.startswith("nb_historial")][0]]
    nb = pd.read_csv(f"{N}{r}_final/{r}/predicciones_validacion_nb.csv.gz", dtype={"id_tubo": str})
    sv = pd.read_csv(f"{S}{r}/predicciones_2025.csv.gz").merge(
        pd.read_csv(OUT + f"mapa_id_{r}.csv.gz", dtype={"ID_Tramo": str, "orden_generacion": str}), on=["id", "empresa"])
    sv["id_tubo"] = sv.empresa + "|" + sv.ID_Tramo + "|" + sv.orden_generacion
    d = sv.merge(nb.drop(columns="anio"), on="id_tubo", how="inner", suffixes=("", "_nb"))
    assert (d.n_fallas == d.n_fallas_nb).all() and len(d) == len(sv), f"{r}: llaves no calzan ({len(d)} de {len(sv)})"
    d["p_weibull"], d["p_rsf"] = d.pred_weibull_p, d.pred_rsf_p
    d["pb_nb"], d["pb_nb_historial"] = p_nb(d.pred_nb, th_nb), p_nb(d.pred_nb_historial, th_h)
    datos[r] = d
    pb = {"Binomial negativa": "pb_nb", "Binomial negativa táctica": "pb_nb_historial", "Weibull PH": "p_weibull", "Random Survival Forest": "p_rsf"}
    for m, c in pb.items():
        t_bin.append({"red": r, "modelo": m, "tramo_anio_con_falla": int(d.y.sum()), "pred": d[c].sum(),
                      "obs_pred": d.y.sum() / d[c].sum(), "logloss_x1000": 1000 * logloss(d.y.values, d[c].values),
                      "brier_x1000": 1000 * np.mean((d.y - d[c]) ** 2), "auc_indice_c": auc(d.y.values, d[c].values),
                      "captura_top10_km_pct": captura(d, c, "y")})
        for g, col in [("empresa", t_emp), ("material_grupo", t_mat)]:
            a = d.groupby(g).agg(obs=("y", "sum"), pred=(c, "sum")).reset_index().rename(columns={g: "grupo"})
            col.append(a.assign(red=r, modelo=m, obs_pred=a.obs / a.pred))
        q = pd.qcut(rankdata(d[c], method="ordinal"), 10, labels=False)
        a = d.groupby(q).agg(obs=("y", "mean"), pred=(c, "mean")).reset_index(names="decil")
        t_dec.append(a.assign(red=r, modelo=m, decil=a.decil + 1))
    for m, c in [("Binomial negativa", "pred_nb"), ("Binomial negativa táctica", "pred_nb_historial")]:
        t_cnt.append({"red": r, "modelo": m, "fallas_obs": int(d.n_fallas.sum()), "fallas_pred": d[c].sum(),
                      "obs_pred": d.n_fallas.sum() / d[c].sum(), "devianza_poisson_media": dev_poisson(d.n_fallas.values, d[c].values),
                      "mae": np.mean(np.abs(d.n_fallas - d[c])), "captura_top10_km_pct": captura(d, c, "n_fallas")})
    for m, c in [("Weibull PH", "p_weibull"), ("Random Survival Forest", "p_rsf")]:  # lo que se pierde al contar tramo-años
        t_cnt.append({"red": r, "modelo": m + " (Σ probabilidad)", "fallas_obs": int(d.n_fallas.sum()), "fallas_pred": d[c].sum(),
                      "obs_pred": d.n_fallas.sum() / d[c].sum(), "devianza_poisson_media": np.nan, "mae": np.nan,
                      "captura_top10_km_pct": captura(d, c, "n_fallas")})

t_bin = pd.DataFrame(t_bin); t_cnt = pd.DataFrame(t_cnt)
t_emp = pd.concat(t_emp); t_mat = pd.concat(t_mat); t_dec = pd.concat(t_dec)
guardar(t_bin.round(4), "T4_1_benchmark_probabilidad_falla.csv")
guardar(t_cnt.round(4), "T4_2_benchmark_numero_fallas.csv")
guardar(pd.concat([t_emp.assign(nivel="empresa"), t_mat.assign(nivel="material")])
        .pivot_table(index=["red", "nivel", "grupo"], columns="modelo", values="obs_pred").round(3).reset_index(),
        "T4_3_obs_pred_empresa_material.csv")

# ------------------------------------------------------------------ curvas λ(edad) y plausibilidad
def k_weibull(r):
    f = pd.read_csv(f"{S}{r}/weibull_forma.csv"); f = f[f.estado.astype(str) == "0"]
    return dict(zip(f.material_grupo, f.k))


def g_weibull(k, t):  # crecimiento anual relativo del riesgo discreto Weibull: λ(t) ∝ (t+1)^k − t^k
    t = np.asarray(t, float); return ((t + 2) ** k - (t + 1) ** k) / ((t + 1) ** k - t ** k) - 1


def acotar(lam, edades, a_max, k):
    """Hasta a_max: curva LCC de la binomial negativa. Después: crece a max(piso, min(crec. NB, crec. Weibull))."""
    lam = np.asarray(lam, float).copy(); out = lam.copy()
    for i in range(1, len(edades)):
        if edades[i] <= a_max: continue
        g_nb = lam[i] / lam[i - 1] - 1
        g = max(PISO, min(g_nb, g_weibull(k, edades[i - 1])))
        out[i] = out[i - 1] * (1 + g)
    return out


def plaus(lam, edades, a_max):
    lam = np.asarray(lam, float); e = np.asarray(edades)
    g = lam[1:] / lam[:-1] - 1; fuera = e[1:] > a_max
    gf = (lam[-1] / lam[e == a_max][0]) ** (1 / (e[-1] - a_max)) - 1 if a_max < e[-1] else np.nan
    return {"min_lambda": lam.min(), "pct_anios_decrece": 100 * np.mean(g < -0.005),
            "pct_anios_decrece_dentro": 100 * np.mean(g[~fuera] < -0.005),
            "crec_anual_fuera_pct": 100 * gf, "mult_100_vs_max_obs": lam[-1] / lam[e == a_max][0],
            "pasa": bool(lam.min() > 0 and np.mean(g < -0.005) == 0 and gf >= PISO - 1e-9)}


t_pl, curvas = [], {}
for r in REDES:
    k = k_weibull(r); ro = pd.read_csv(f"{N}{r}_final/{r}/rango_edad_observado.csv").set_index("material_grupo")
    ci = pd.read_csv(f"{N}{r}_final/{r}/cohortes_info.csv")
    la = pd.read_csv(f"{N}{r}_final/{r}/lambda_age.csv"); ll = pd.read_csv(f"{N}{r}_final/{r}/lambda_age_lcc.csv")
    w = pd.read_csv(f"{S}{r}/weibull_curva_edad.csv"); rf = pd.read_csv(f"{S}{r}/rsf_curva_edad.csv")
    for m in MAT[r]:
        a_max = int(ro.loc[m, "edad_max_obs"]); e = np.arange(0, 101)
        cand = ci[(ci.empresa == "AGUAS ANDINAS") & (ci.material_grupo == m)]
        if not len(cand): cand = ci[(ci.empresa == "ESVAL") & (ci.material_grupo == m)]
        coh = cand.sort_values("long_total_m", ascending=False).iloc[0].cohorte_id   # cohorte de mayor longitud
        nb = la[la.cohorte_id == coh].set_index("edad").lambda_per_km.reindex(e).values
        lc = ll[ll.cohorte_id == coh].set_index("edad").lambda_per_km.reindex(e).values
        ac = acotar(lc, e, a_max, k[m])
        cv = {"Binomial negativa": nb, "Binomial negativa LCC (piso)": lc, "Binomial negativa acotada": ac,
              "Weibull PH": w[w.material_grupo == m].set_index("edad").lambda_km.reindex(e).values,
              "Random Survival Forest": rf[rf.material_grupo == m].set_index("edad").lambda_km.reindex(e).values}
        curvas[(r, m)] = (e, cv, a_max, int(ro.loc[m, "edad_min_obs"]))
        for mod, v in cv.items():
            t_pl.append({"red": r, "material_grupo": m, "modelo": mod, "edad_max_obs": a_max, "k_weibull": k[m], **plaus(v, e, a_max)})
t_pl = pd.DataFrame(t_pl); guardar(t_pl.round(4), "T4_4_plausibilidad_lambda_edad.csv")

# ------------------------------------------------------------------ efecto del acotamiento sobre la red real (horizonte 30 años)
t_ef, lam_acot = [], {}
for r in REDES:
    k = k_weibull(r); ro = pd.read_csv(f"{N}{r}_final/{r}/rango_edad_observado.csv").set_index("material_grupo")
    ci = pd.read_csv(f"{N}{r}_final/{r}/cohortes_info.csv"); ll = pd.read_csv(f"{N}{r}_final/{r}/lambda_age_lcc.csv")
    ei = pd.read_csv(f"{N}{r}_final/{r}/edad_inicial.csv")
    ll = ll.merge(ci[["cohorte_id", "material_grupo"]], on="cohorte_id").sort_values(["cohorte_id", "edad"])
    ll["lambda_acot_per_km"] = ll.groupby("cohorte_id", group_keys=False).apply(
        lambda g: pd.Series(acotar(g.lambda_per_km.values, g.edad.values, int(ro.loc[g.material_grupo.iloc[0], "edad_max_obs"]),
                                   k[g.material_grupo.iloc[0]]), index=g.index))
    lam_acot[r] = ll
    b = ei[ei.long_block_m > 0].merge(ci[["cohorte_id", "material_grupo"]], on="cohorte_id")
    lk = ll.set_index(["cohorte_id", "edad"])
    for h in [0, 30]:
        idx = list(zip(b.cohorte_id, np.minimum(b.edad + h, ll.edad.max())))
        b[f"f_lcc_{h}"] = b.long_block_m / 1000 * lk.loc[idx, "lambda_per_km"].values
        b[f"f_acot_{h}"] = b.long_block_m / 1000 * lk.loc[idx, "lambda_acot_per_km"].values
    b["sale_rango"] = b.edad + 30 > b.material_grupo.map(ro.edad_max_obs)
    g = b.groupby("material_grupo").agg(km=("long_block_m", lambda x: x.sum() / 1000), f0=("f_lcc_0", "sum"),
                                         f30_lcc=("f_lcc_30", "sum"), f30_acot=("f_acot_30", "sum")).reset_index()
    g["pct_km_fuera_rango_en_30"] = g.material_grupo.map(b.groupby("material_grupo").apply(lambda x: 100 * x.long_block_m[x.sale_rango].sum() / x.long_block_m.sum()))
    tot = g.sum(numeric_only=True); tot["material_grupo"] = "TOTAL"
    tot["pct_km_fuera_rango_en_30"] = 100 * b.long_block_m[b.sale_rango].sum() / b.long_block_m.sum()
    g = pd.concat([g, tot.to_frame().T]); g["mult30_lcc"] = g.f30_lcc / g.f0; g["mult30_acot"] = g.f30_acot / g.f0
    t_ef.append(g.assign(red=r))
t_ef = pd.concat(t_ef)[["red", "material_grupo", "km", "pct_km_fuera_rango_en_30", "f0", "f30_lcc", "f30_acot", "mult30_lcc", "mult30_acot"]]
guardar(t_ef.round(3), "T4_5_efecto_acotamiento_red_30_anios.csv")
for r, ll in lam_acot.items():
    os.makedirs(OUT + f"lambda_lcc_acotada/{r}", exist_ok=True)
    ll.assign(lambda_per_km=ll.lambda_acot_per_km, lambda_per_m=ll.lambda_acot_per_km / 1000)[["cohorte_id", "edad", "lambda_per_m", "lambda_per_km"]] \
      .to_csv(OUT + f"lambda_lcc_acotada/{r}/lambda_age_lcc_acotada.csv", index=False)

# ------------------------------------------------------------------ síntesis
NB_MIN = {"AP": 3.5, "AS": 1.5}
cost = {r: pd.read_csv(f"{S}{r}/costo_ajuste.csv").set_index("modelo").minutos for r in REDES}
sint = []
for r in REDES:
    for m in MODELOS.values():
        b = t_bin[(t_bin.red == r) & (t_bin.modelo == m)].iloc[0]
        e = t_emp[(t_emp.red == r) & (t_emp.modelo == m)]; peor = e.iloc[np.argmax(np.abs(np.log(e.obs_pred)))]
        pl = t_pl[(t_pl.red == r) & (t_pl.modelo == ("Binomial negativa" if m.startswith("Binomial") else m))]
        sint.append({"red": r, "modelo": m, "auc_indice_c": b.auc_indice_c, "logloss_x1000": b.logloss_x1000,
                     "captura_top10_km_pct": b.captura_top10_km_pct, "obs_pred": b.obs_pred,
                     "peor_empresa": f"{peor.grupo.title()} {peor.obs_pred:.2f}",
                     "predice_numero_fallas": m.startswith("Binomial"),
                     "entrega_curva_edad_por_cohorte": m in ("Binomial negativa", "Weibull PH", "Random Survival Forest"),
                     "materiales_curva_plausible": f"{int(pl.pasa.sum())} de {len(pl)}" if m != "Binomial negativa táctica" else "no aplica",
                     "minutos_ajuste": {"Weibull PH": cost[r].get("Weibull PH"), "Random Survival Forest": cost[r].get("RSF"),
                                        # binomiales: informe Rmd completo (Poisson, NB, NB táctica, prueba de ceros), medido en la corrida final
                                        "Binomial negativa": NB_MIN[r], "Binomial negativa táctica": NB_MIN[r]}.get(m)})
sint = pd.DataFrame(sint); guardar(sint.round(4), "T4_6_sintesis_benchmark.csv")

# ------------------------------------------------------------------ figuras
fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.2))
for ax, r in zip(axs, REDES):
    for m in MODELOS.values():
        a = t_dec[(t_dec.red == r) & (t_dec.modelo == m)]
        ax.plot(a.pred, a.obs, marker="o", ms=3, lw=1.2, color=COL[m], label=m)
    lim = t_dec[t_dec.red == r][["obs", "pred"]].max().max() * 1.05
    ax.plot([0, lim], [0, lim], color="grey", lw=0.8, ls=":"); ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ax.set_title("Agua potable" if r == "AP" else "Alcantarillado", fontsize=8.5, loc="left")
    ax.set_xlabel("Probabilidad predicha media"); ax.set_ylabel("Proporción observada" if r == "AP" else "")
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=7.5)
fig.tight_layout(rect=(0, 0.14, 1, 1)); fig.savefig(OUT + "F4_1_calibracion_deciles.png", dpi=220); plt.close(fig)

for r, fid in [("AP", "F4_2"), ("AS", "F4_3")]:
    if r not in REDES: continue
    mats = MAT[r]; nc = 3 if len(mats) > 4 else 2; nr = int(np.ceil(len(mats) / nc))
    fig, axs = plt.subplots(nr, nc, figsize=(6.6, 2.3 * nr + 0.5), squeeze=False)
    for i, m in enumerate(mats):
        ax = axs[i // nc][i % nc]; e, cv, a_max, a_min = curvas[(r, m)]
        ax.plot(e, cv["Binomial negativa LCC (piso)"], color="#1f4e79", lw=1.2, ls="--", label="Binomial negativa (LCC con piso)")
        ax.plot(e, cv["Binomial negativa acotada"], color="#1f4e79", lw=1.8, label="Binomial negativa acotada")
        ax.axvspan(a_min, a_max, color="grey", alpha=0.12, lw=0)
        ax.set_title(m, fontsize=8.5, loc="left"); ax.set_ylim(bottom=0); ax.set_xlim(0, 100)
        if i % nc == 0: ax.set_ylabel("Fallas por km-año")
        if i // nc == nr - 1 or i + nc >= len(mats): ax.set_xlabel("Edad (años)")
    for j in range(len(mats), nr * nc): axs[j // nc][j % nc].axis("off")
    h, l = axs[0][0].get_legend_handles_labels()
    h.append(plt.Rectangle((0, 0), 1, 1, color="grey", alpha=0.12)); l.append("Rango de edad observado (p1–p99)")
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.09 if nr > 1 else 0.14, 1, 1)); fig.savefig(OUT + f"{fid}_lambda_acotada_{r}.png", dpi=220); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for t in [t_bin, t_cnt, sint, t_pl, t_ef]: print(t.round(3).to_string(), "\n")
