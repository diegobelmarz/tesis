"""Fase 6.5 (a, c, d) y 6.7 — Verificaciones de datos y figura de asignación espacial. Salidas en resultados/analisis/fase6/."""
import pathlib
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import glob, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = str(C.RES_ANALISIS / "fase6/") + "/"; AT = str(C.D_PRED) + "/"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
SJ = str(C.D_PRED / "opcionales") + "/"
NOMBRE = {"AGUAS ANDINAS": "Aguas Andinas", "AGUAS DEL VALLE": "Aguas del Valle", "ESSBIO": "Essbio", "ESVAL": "Esval", "SURALIS": "Suralis"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
guardar = lambda df, n: df.to_csv(OUT + n, index=False, encoding="utf-8-sig")
P = {r: pd.read_csv(str(C.PANEL_CSV[r]), dtype={"ID_Tramo": str},
                    usecols=["empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad", "anio_instalacion",
                             "material_grupo", "longitud_m", "fila_renovacion", "anio_instalacion_sospechoso"]) for r in ["AP", "AS"]}

# ---------------------------------------------------------------- 6.5a Fallas anteriores al tramo vigente
aud = {"AP": pd.read_csv(AT + "auditoria_fallas_AP_imputado.csv"), "AS": pd.read_csv(AT + "auditoria_fallas_AS_imputado.csv")}
t5a = []
for r, p in P.items():
    gen = p.assign(gen=np.where(p.orden_generacion == 0, "vigente", np.where(p.orden_generacion == -1, "anterior_1", "anterior_2_o_mas"))) \
           .pivot_table(index="empresa", columns="gen", values="n_fallas", aggfunc="sum", fill_value=0)
    a = aud[r]
    exc = a[a.criterio_cod == 5].groupby("empresa").fallas.sum()
    reas = a[(a.criterio_cod == 6) & (a.detalle == "tubo anterior")].groupby("empresa").fallas.sum()
    t = gen.assign(reasignadas_panel=gen.get("anterior_1", 0) + gen.get("anterior_2_o_mas", 0),
                   reasignadas_auditoria=reas, excluidas_auditoria=exc).fillna(0).reset_index()
    tot = t.sum(numeric_only=True); tot["empresa"] = "TOTAL"; t = pd.concat([t, tot.to_frame().T])
    t["pct_reasignadas_de_imposibles"] = 100 * t.reasignadas_panel / (t.reasignadas_panel + t.excluidas_auditoria)
    t5a.append(t.assign(red=r))
t5a = pd.concat(t5a); guardar(t5a.round(2), "T6_14_fallas_anteriores_al_tramo_vigente.csv")

# ---------------------------------------------------------------- 6.5c Aguas Andinas AP, año de instalación 1976
b = P["AP"][(P["AP"].anio == 2025) & (P["AP"].orden_generacion == 0) & (P["AP"].empresa == "AGUAS ANDINAS")]
km = b.groupby("anio_instalacion").longitud_m.sum().div(1000)
km = km.reindex(range(int(km.index.min()), 2026), fill_value=0)
km_emp = b.longitud_m.sum() / 1000
filas = []
for y in range(1965, 1991):
    vec = [km.get(v, 0) for v in range(y - 5, y + 6) if v != y]
    med = np.median(vec)
    filas.append({"anio_instalacion": y, "km": km.get(y, 0), "pct_km_empresa": 100 * km.get(y, 0) / km_emp,
                  "mediana_vecinos_5": med, "razon_vs_mediana": km.get(y, 0) / med if med > 0 else np.nan,
                  "pct_sospechoso": 100 * b.loc[b.anio_instalacion == y, "anio_instalacion_sospechoso"].astype(str).str.lower().eq("true").mean() if (b.anio_instalacion == y).any() else np.nan})
t5c = pd.DataFrame(filas)
t5c["relleno_regla_3pct_10x"] = (t5c.pct_km_empresa > 3) & (t5c.razon_vs_mediana > 10)
t5c["supera_4x"] = t5c.razon_vs_mediana > 4
guardar(t5c.round(3), "T6_15_aguas_andinas_AP_km_por_anio_1965_1990.csv")
mat76 = b[b.anio_instalacion == 1976].groupby("material_grupo").longitud_m.sum().div(1000)
mat_vec = b[b.anio_instalacion.between(1971, 1981) & (b.anio_instalacion != 1976)].groupby("material_grupo").longitud_m.sum().div(1000) / 10
guardar(pd.DataFrame({"km_1976": mat76, "km_promedio_vecinos_1971_1981": mat_vec}).fillna(0).round(2).reset_index(), "T6_15b_aguas_andinas_AP_1976_por_material.csv")

fig, ax = plt.subplots(figsize=(6.4, 3.2))
ax.bar(t5c.anio_instalacion, t5c.km, color=np.where(t5c.anio_instalacion == 1976, "#c55a11", "#1f4e79"), width=0.8)
ax.plot(t5c.anio_instalacion, t5c.mediana_vecinos_5 * 4, color="grey", lw=1, ls=":", label="4 × mediana de los ±5 años")
ax.plot(t5c.anio_instalacion, t5c.mediana_vecinos_5 * 10, color="black", lw=1, ls="--", label="10 × mediana (regla de relleno)")
ax.set_xlabel("Año de instalación"); ax.set_ylabel("Km de red vigente en 2025"); ax.legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig(OUT + "F6_8_aguas_andinas_AP_km_por_anio_instalacion.png", dpi=220); plt.close(fig)

# T1_6 y F1_4 con y sin 1976 en Aguas Andinas
TASA_SISS, TASA_TEORICA = 0.40, 1.33
t16, serie = [], {}
for variante, quitar in [("con 1976", False), ("sin 1976 en Aguas Andinas", True)]:
    for r, p in P.items():
        b0 = p[(p.anio == 2025) & (p.orden_generacion == 0)]
        if quitar: b0 = b0[~((b0.empresa == "AGUAS ANDINAS") & (b0.anio_instalacion == 1976))] if r == "AP" else b0
        for emp, x in list(b0.groupby("empresa")) + [("TOTAL", b0)]:
            km_tot = x.longitud_m.sum() / 1000
            c = [x.loc[x.edad == 75 - (a - 2025), "longitud_m"].sum() / 1000 / km_tot * 100 for a in range(2026, 2056)]
            if emp == "TOTAL": serie[(r, variante)] = c
            t16.append({"red": r, "variante": variante, "empresa": emp,
                        "pct_sobre_75_2025": 100 * x.loc[x.edad >= 75, "longitud_m"].sum() / 1000 / km_tot,
                        "pct_anual_2026_2035": np.mean(c[:10]), "pct_anual_2036_2045": np.mean(c[10:20]),
                        "pct_anual_2046_2055": np.mean(c[20:]), "pct_anual_2026_2055": np.mean(c),
                        "pct_en_2051": c[2051 - 2026]})
t16 = pd.DataFrame(t16); guardar(t16.round(3), "T6_16_necesidad_reposicion_con_y_sin_1976.csv")
fig, ax = plt.subplots(figsize=(6.4, 3.4))
anios = np.arange(2026, 2056)
for (r, v), c in serie.items():
    if r != "AP" and v != "con 1976": continue
    ax.plot(anios, pd.Series(c).rolling(3, center=True, min_periods=1).mean(), lw=1.8,
            color={"AP": "#1f4e79", "AS": "#c55a11"}[r], ls="-" if v == "con 1976" else "--",
            label=f"{r}: km que cumplen 75 años" + ("" if v == "con 1976" else ", sin 1976 en Aguas Andinas"))
ax.axhline(TASA_SISS, color="black", lw=0.9, ls="--", label="Renovación informada SISS (0,40%)")
ax.axhline(TASA_TEORICA, color="black", lw=0.9, ls=":", label="Renovación teórica, vida útil 75 años (1,33%)")
ax.set_xlabel("Año"); ax.set_ylabel("% de los km de la red 2025 por año"); ax.set_ylim(bottom=0)
ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.18))
fig.tight_layout(); fig.savefig(OUT + "F6_9_red_que_cumple_75_anios_con_y_sin_1976.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- 6.5d Cómo se detecta una renovación en el panel
t5d = []
for r, p in P.items():
    ren = p[p.fila_renovacion.astype(str).str.lower().eq("true")]
    vig = p[p.orden_generacion == 0].groupby(["empresa", "ID_Tramo"]).anio_instalacion.first().rename("anio_inst_vigente")
    ren = ren.join(vig, on=["empresa", "ID_Tramo"])
    t5d.append({"red": r, "filas_renovacion": len(ren), "tramos_renovados": ren[["empresa", "ID_Tramo"]].drop_duplicates().shape[0],
                "km_renovados": ren.longitud_m.sum() / 1000,
                "pct_filas_renov_en_generacion_anterior": 100 * (ren.orden_generacion < 0).mean(),
                "pct_anio_fila_igual_anio_inst_vigente_menos_1": 100 * (ren.anio == ren.anio_inst_vigente - 1).mean(),
                "pct_anio_fila_igual_anio_inst_vigente": 100 * (ren.anio == ren.anio_inst_vigente).mean(),
                "anio_min_renovacion": int(ren.anio.min()), "anio_max_renovacion": int(ren.anio.max()),
                "tramos_vigentes_instalados_2018_2025_km": p[(p.anio == 2025) & (p.orden_generacion == 0) & (p.anio_instalacion >= 2018)].longitud_m.sum() / 1000})
guardar(pd.DataFrame(t5d).round(3), "T6_17_deteccion_renovacion_panel.csv")

# ---------------------------------------------------------------- 6.7 Asignación espacial de las fallas a tramos
# Necesita el cruce falla-tramo con su método (datos/prediccion/opcionales/asignacion_{AP,AS}.parquet), que no está en el
# repositorio. Si falta, se omiten T6_18 y las Figuras C.1 y C.2 del informe, y el resto de la fase sigue igual.
if all(pathlib.Path(SJ + f"asignacion_{r}.parquet").exists() for r in ["AP", "AS"]):
    t7 = []
    for r in ["AP", "AS"]:
        a = pd.read_parquet(SJ + f"asignacion_{r}.parquet", columns=["empresa", "anio", "metodo", "distancia_m"])
        cat = np.select([a.metodo == "codigo", (a.metodo == "cercania") & (a.distancia_m <= 5), a.metodo == "cercania",
                         (a.metodo == "sin_asignar") & (a.distancia_m > 20) & (a.distancia_m <= 30)],
                        ["Código de tramo", "Cercanía ≤ 5 m", "Cercanía 5–20 m", "Sin tramo, 20–30 m"], "Sin tramo, > 30 m o sin capa")
        g = pd.crosstab(a.empresa, cat); g["total"] = g.sum(axis=1)
        tot = g.sum().to_frame("TOTAL").T; g = pd.concat([g, tot])
        pct = g.drop(columns="total").div(g.total, axis=0).mul(100).add_prefix("pct_ ")
        t7.append(pd.concat([g, pct], axis=1).reset_index(names="empresa").assign(red=r))
    t7 = pd.concat(t7); guardar(t7.round(2), "T6_18_asignacion_espacial_por_metodo.csv")
    ORD = ["Código de tramo", "Cercanía ≤ 5 m", "Cercanía 5–20 m", "Sin tramo, 20–30 m", "Sin tramo, > 30 m o sin capa"]
    COLS = ["#1f4e79", "#548235", "#a9d18e", "#f4b183", "#c00000"]
    for r, fid in [("AP", "F6_10"), ("AS", "F6_11")]:
        s = t7[(t7.red == r)].set_index("empresa")
        fig, ax = plt.subplots(figsize=(6.4, 3.2)); left = np.zeros(len(s))
        etq = [NOMBRE.get(e, "Total") for e in s.index]
        for c, col in zip(ORD, COLS):
            v = s.get("pct_ " + c, pd.Series(0, index=s.index)).fillna(0).values
            ax.barh(etq, v, left=left, color=col, label=c); left += v
        ax.invert_yaxis(); ax.set_xlabel("% de los eventos de falla"); ax.set_xlim(0, 100)
        ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.45, -0.2))
        fig.tight_layout(); fig.savefig(OUT + f"{fid}_asignacion_espacial_{r}.png", dpi=220, bbox_inches="tight"); plt.close(fig)
else:
    print("Aviso: sin datos/prediccion/opcionales/asignacion_*.parquet; se omiten T6_18, F6_10 y F6_11.")
    t7 = pd.DataFrame()

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for t in [t5a, t5c, pd.DataFrame(t5d), t16[t16.empresa.isin(["AGUAS ANDINAS", "TOTAL"])], t7]: print(t.round(2).to_string(), "\n")
print(mat76, mat_vec)
