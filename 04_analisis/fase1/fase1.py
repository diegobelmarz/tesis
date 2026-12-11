"""Fase 1 — Diagnóstico de la red: edad, renovación y km. Salidas en resultados/analisis/fase1/."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

A = str(C.D_PRED) + "/"
PANEL = {"AP": str(C.PANEL["AP"]),
         "AS": str(C.PANEL["AS"])}
OUT = str(C.RES_ANALISIS / "fase1/") + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
RELLENO = pd.read_csv(str(C.RES_ANALISIS / "fase0/T0_8_anios_instalacion_relleno.csv"))
EMP = ["AGUAS ANDINAS", "AGUAS DEL VALLE", "ESSBIO", "ESVAL", "SURALIS"]
NOMBRE = {"AGUAS ANDINAS": "Aguas Andinas", "AGUAS DEL VALLE": "Aguas del Valle", "ESSBIO": "Essbio", "ESVAL": "Esval", "SURALIS": "Suralis"}
MAT = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
       "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
TASA_SISS, TASA_TEORICA = 0.40, 100 / 75
BANDAS = [0, 10, 20, 30, 40, 50, 60, 70, 75, 1000]
ETQ = ["0–10", "10–20", "20–30", "30–40", "40–50", "50–60", "60–70", "70–75", ">75"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")

cols = ["empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad", "anio_instalacion",
        "material_grupo", "longitud_m", "anio_instalacion_sospechoso", "fila_renovacion"]
P = {}
for r in PANEL:
    p = pd.read_parquet(PANEL[r], columns=cols)
    for c in ["empresa", "material_grupo", "particion"]: p[c] = p[c].astype(str)
    rel = RELLENO[RELLENO.red == r][["empresa", "anio_instalacion"]].assign(relleno=True)
    p = p.merge(rel, on=["empresa", "anio_instalacion"], how="left")
    # Edad imposible: asbesto cemento prohibido en Chile desde 2001 (D.S. N° 656/2000, Minsal)
    p["ac_post_prohibicion"] = (p.material_grupo == "Asbesto Cemento") & (p.anio_instalacion >= 2001)
    p["anio_dudoso"] = p.relleno.fillna(False).astype(bool) | p.anio_instalacion_sospechoso | p.ac_post_prohibicion
    p["banda"] = pd.cut(p.edad, BANDAS, right=False, labels=ETQ)
    P[r] = p

# ------------------------------------------------ 1.1 Red vigente 2025 por edad
t11, t11b = [], []
for r, p in P.items():
    b = p[(p.anio == 2025) & (p.orden_generacion == 0)]
    g = b.groupby(["empresa", "material_grupo", "banda"], observed=False).longitud_m.sum().div(1000).reset_index(name="km")
    g["red"] = r; t11.append(g)
    for nivel, keys in [("empresa", ["empresa"]), ("material", ["material_grupo"]), ("red", [])]:
        gg = b.groupby(keys) if keys else [("Total", b)]
        for k, x in gg:
            km = x.longitud_m.sum() / 1000
            t11b.append({"red": r, "nivel": nivel, "grupo": k if isinstance(k, str) else (k[0] if keys else "Total"),
                         "km": round(km), "edad_media_km": round(np.average(x.edad, weights=x.longitud_m), 1),
                         "pct_km_mas_50": round(100 * x.loc[x.edad > 50, "longitud_m"].sum() / 1000 / km, 1),
                         "pct_km_mas_75": round(100 * x.loc[x.edad > 75, "longitud_m"].sum() / 1000 / km, 1),
                         "pct_km_edad_dudosa": round(100 * x.loc[x.anio_dudoso, "longitud_m"].sum() / 1000 / km, 1)})
t11 = pd.concat(t11); t11["km"] = t11.km.round(1)
guardar(t11.pivot_table(index=["red", "empresa", "material_grupo"], columns="banda", values="km", observed=False).reset_index(), "T1_1_km_red_2025_edad_material_empresa.csv")
t11b = pd.DataFrame(t11b); guardar(t11b, "T1_2_resumen_edad_red_2025.csv")

for r, fid in [("AP", "F1_1"), ("AS", "F1_2")]:
    g = t11[t11.red == r].groupby(["empresa", "banda"], observed=False).km.sum().unstack()
    g = g.loc[EMP]; pct = 100 * g.div(g.sum(axis=1), axis=0)
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    cmap = plt.get_cmap("YlOrBr", len(ETQ) + 2)
    left = np.zeros(len(pct))
    for i, c in enumerate(ETQ):
        ax.barh([NOMBRE[e] for e in pct.index], pct[c], left=left, color=cmap(i + 1), edgecolor="white", lw=0.4, label=c)
        left += pct[c].values
    ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("% de los km de red vigente en 2025")
    ax.legend(title="Edad (años)", ncol=9, fontsize=6.5, title_fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.22), handlelength=1)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_distribucion_edad_red_{r}.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 1.2 Renovación observada vs instalada
t12 = []
for r, p in P.items():
    red_km = p.groupby(["empresa", "anio"]).longitud_m.sum().div(1000)
    ren = p[p.fila_renovacion].groupby(["empresa", "anio"]).longitud_m.sum().div(1000)
    base = p[(p.anio == 2025) & (p.orden_generacion == 0)]
    inst = base.groupby(["empresa", "anio_instalacion"]).longitud_m.sum().div(1000)
    inst.index.names = ["empresa", "anio"]
    df = pd.DataFrame({"km_red": red_km, "km_renovados_detectados": ren, "km_instalados_catastro_2025": inst}).fillna(0).reset_index()
    df = df[df.anio.between(2018, 2025)]; df["red"] = r
    t12.append(df)
t12 = pd.concat(t12)
t12["pct_renovacion_detectada"] = 100 * t12.km_renovados_detectados / t12.km_red
t12["pct_instalado"] = 100 * t12.km_instalados_catastro_2025 / t12.km_red
guardar(t12.round(3), "T1_3_renovacion_anual_empresa.csv")
res12 = t12.groupby(["red", "empresa"]).agg(km_red_prom=("km_red", "mean"), km_renov_anual=("km_renovados_detectados", "mean"),
                                           km_inst_anual=("km_instalados_catastro_2025", "mean")).reset_index()
tot12 = t12.groupby(["red", "anio"])[["km_red", "km_renovados_detectados", "km_instalados_catastro_2025"]].sum().groupby("red").mean().reset_index()
tot12["empresa"] = "TOTAL"; tot12 = tot12.rename(columns={"km_red": "km_red_prom", "km_renovados_detectados": "km_renov_anual", "km_instalados_catastro_2025": "km_inst_anual"})
res12 = pd.concat([res12, tot12])
res12["pct_renovacion_detectada"] = 100 * res12.km_renov_anual / res12.km_red_prom
res12["pct_instalado_cota_sup"] = 100 * res12.km_inst_anual / res12.km_red_prom
guardar(res12.round(3), "T1_4_renovacion_promedio_2018_2025.csv")

fig, ax = plt.subplots(figsize=(6.4, 3.4))
x = np.arange(len(EMP)); w = 0.2
for j, (r, col) in enumerate([("AP", "#1f4e79"), ("AS", "#c55a11")]):
    s = res12[(res12.red == r) & (res12.empresa != "TOTAL")].set_index("empresa").loc[EMP]
    ax.bar(x + (2 * j - 1.5) * w, s.pct_renovacion_detectada, w, color=col, label=f"{r}: renovación detectada")
    ax.bar(x + (2 * j - 0.5) * w, s.pct_instalado_cota_sup, w, color=col, alpha=0.35, label=f"{r}: km instalados (cota superior)")
ax.axhline(TASA_SISS, color="black", lw=0.9, ls="--"); ax.text(4.55, TASA_SISS, " 0,40%\n informe SISS", fontsize=7, va="center")
ax.axhline(TASA_TEORICA, color="black", lw=0.9, ls=":"); ax.text(4.55, TASA_TEORICA, " 1,33%\n vida útil 75 años", fontsize=7, va="center")
ax.set_xticks(x); ax.set_xticklabels([NOMBRE[e].replace(" ", "\n", 1) for e in EMP]); ax.set_ylabel("% de los km de red por año (2018–2025)")
ax.set_xlim(-0.6, 5.2); ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper left")
fig.tight_layout(); fig.savefig(OUT + "F1_3_renovacion_vs_referencias.png", dpi=220); plt.close(fig)

# ------------------------------------------------ 1.2b ¿Cuánta red llega a 75 años?
t13 = []
for r, p in P.items():
    b0 = p[(p.anio == 2025) & (p.orden_generacion == 0)]
    for variante, b in [("toda la red", b0), ("sin años de instalación dudosos", b0[~b0.anio_dudoso])]:
        for emp, x in list(b.groupby("empresa")) + [("TOTAL", b)]:
            km_tot = x.longitud_m.sum() / 1000
            stock = x.loc[x.edad >= 75, "longitud_m"].sum() / 1000
            for anio in range(2026, 2056):
                cumple = x.loc[x.edad == 75 - (anio - 2025), "longitud_m"].sum() / 1000
                t13.append({"red": r, "variante": variante, "empresa": emp, "anio": anio, "km_cumplen_75": cumple,
                            "pct_red_cumple_75": 100 * cumple / km_tot, "pct_red_sobre_75_en_2025": 100 * stock / km_tot})
t13 = pd.DataFrame(t13); guardar(t13.round(3), "T1_5_red_que_cumple_75_anios_2026_2055.csv")
res13 = t13.groupby(["red", "variante", "empresa"]).agg(pct_sobre_75_2025=("pct_red_sobre_75_en_2025", "first"),
                                           pct_anual_cumple_75_2026_2035=("pct_red_cumple_75", lambda s: s.iloc[:10].mean()),
                                           pct_anual_cumple_75_2036_2045=("pct_red_cumple_75", lambda s: s.iloc[10:20].mean()),
                                           pct_anual_cumple_75_2046_2055=("pct_red_cumple_75", lambda s: s.iloc[20:30].mean()),
                                           pct_anual_cumple_75_2026_2055=("pct_red_cumple_75", "mean")).reset_index()
guardar(res13.round(2), "T1_6_necesidad_reposicion_por_edad.csv")

fig, ax = plt.subplots(figsize=(6.4, 3.4))
for r, col in [("AP", "#1f4e79"), ("AS", "#c55a11")]:
    s = t13[(t13.red == r) & (t13.empresa == "TOTAL") & (t13.variante == "sin años de instalación dudosos")]
    ax.plot(s.anio, s.pct_red_cumple_75.rolling(3, center=True, min_periods=1).mean(), color=col, lw=1.8, label=f"{r}: km que cumplen 75 años")
ax.axhline(TASA_SISS, color="black", lw=0.9, ls="--", label="Renovación informada SISS (0,40%)")
ax.axhline(TASA_TEORICA, color="black", lw=0.9, ls=":", label="Renovación teórica, vida útil 75 años (1,33%)")
ax.set_xlabel("Año"); ax.set_ylabel("% de los km de la red 2025 por año"); ax.set_ylim(bottom=0)
ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.18))
fig.tight_layout(); fig.savefig(OUT + "F1_4_red_que_cumple_75_anios.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 1.3 Edad de las fallas y tasa por edad
t14, t15 = [], []
for r, p in P.items():
    q = p[(p.particion != "excluido") & ~p.anio_dudoso & p.material_grupo.isin(MAT[r])]
    for m, x in q.groupby("material_grupo"):
        f = x[x.n_fallas > 0]; edades = np.repeat(f.edad.values, f.n_fallas.values)
        expo = x.longitud_m.values
        t14.append({"red": r, "material": m, "fallas": int(x.n_fallas.sum()),
                    "edad_falla_p10": np.percentile(edades, 10), "edad_falla_p50": np.percentile(edades, 50),
                    "edad_falla_p90": np.percentile(edades, 90),
                    "edad_red_p50_km": float(np.interp(0.5, np.cumsum(np.sort(x.edad.values) * 0 + expo[np.argsort(x.edad.values)]) / expo.sum(), np.sort(x.edad.values)))})
    g = q.groupby(["material_grupo", "banda"], observed=False).agg(km_anio=("longitud_m", lambda s: s.sum() / 1000), fallas=("n_fallas", "sum")).reset_index()
    g["fallas_por_km_anio"] = np.where(g.km_anio >= 100, g.fallas / g.km_anio, np.nan); g["red"] = r
    t15.append(g)
t14 = pd.DataFrame(t14).round(1); guardar(t14, "T1_7_edad_al_fallar_por_material.csv")
t15 = pd.concat(t15); guardar(t15.round(4), "T1_8_tasa_por_banda_edad_material.csv")

for r, fid in [("AP", "F1_5"), ("AS", "F1_6")]:
    g = t15[t15.red == r]
    fig, ax = plt.subplots(figsize=(6.4, 3.5))
    for m in MAT[r]:
        s = g[g.material_grupo == m]
        ax.plot(range(len(ETQ)), s.fallas_por_km_anio.values, marker="o", ms=3.5, label=m)
    ax.set_xticks(range(len(ETQ))); ax.set_xticklabels(ETQ); ax.set_xlabel("Edad del tubo (años)")
    ax.set_ylabel("Fallas por km-año"); ax.set_ylim(bottom=0); ax.legend(frameon=False, fontsize=7.5)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_tasa_por_edad_{r}.png", dpi=220); plt.close(fig)

for r, fid in [("AP", "F1_7"), ("AS", "F1_8")]:
    q = P[r]; q = q[(q.particion != "excluido") & ~q.anio_dudoso & q.material_grupo.isin(MAT[r])]
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    bins = np.arange(0, 101, 5)
    for m in MAT[r]:
        f = q[(q.material_grupo == m) & (q.n_fallas > 0)]
        h, _ = np.histogram(f.edad, bins=bins, weights=f.n_fallas)
        ax.plot(bins[:-1] + 2.5, 100 * h / h.sum(), marker="o", ms=3, label=m)
    ax.set_xlabel("Edad del tubo al fallar (años)"); ax.set_ylabel("% de las fallas del material"); ax.set_xlim(0, 100)
    ax.legend(frameon=False, fontsize=7.5)
    fig.tight_layout(); fig.savefig(OUT + f"{fid}_edad_al_fallar_{r}.png", dpi=220); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(t11b.to_string()); print(res12.round(3).to_string()); print(res13.round(2).to_string()); print(t14.to_string())
print(t15.pivot_table(index=["red", "material_grupo"], columns="banda", values="fallas_por_km_anio", observed=False).round(3).to_string())
print(t12[t12.empresa == "AGUAS ANDINAS"].round(3).to_string())
