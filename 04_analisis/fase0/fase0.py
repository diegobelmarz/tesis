"""Fase 0 — Cuadratura de datos. Salidas en resultados/analisis/fase0/ (CSV + PNG sin título interno)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import config as C
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import chi2_contingency

A = str(C.D_PRED) + "/"
PANEL = {"AP": str(C.PANEL["AP"]),
         "AS": str(C.PANEL["AS"])}
AUD = {"AP": A + "auditoria_fallas_AP_imputado.csv", "AS": A + "auditoria_fallas_AS_imputado.csv"}
ASIG = {r: str(C.ASIGNACION[r]) for r in ["AP", "AS"]}
OUT = str(C.RES_ANALISIS / "fase0/") + "/"; pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
NOMBRE = {"AGUAS ANDINAS": "Aguas Andinas", "AGUAS DEL VALLE": "Aguas del Valle", "ESSBIO": "Essbio", "ESVAL": "Esval", "SURALIS": "Suralis"}
EMP_ORDEN = ["AGUAS ANDINAS", "AGUAS DEL VALLE", "ESSBIO", "ESVAL", "SURALIS"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

def guardar(df, nombre):
    df.to_csv(OUT + nombre, index=False, encoding="utf-8-sig")

cols = ["empresa", "ID_Tramo", "orden_generacion", "anio", "particion", "n_fallas", "edad", "anio_instalacion",
        "material_grupo", "longitud_m", "anio_instalacion_sospechoso", "material_imputado", "fila_renovacion"]
P = {r: pd.read_parquet(PANEL[r], columns=cols) for r in PANEL}
for r in P:
    P[r]["material_grupo"] = P[r]["material_grupo"].astype(str)
    P[r]["empresa"] = P[r]["empresa"].astype(str)

# ---------------------------------------------------------------- 0.1 Embudo
mat_modelo = {"AP": ["Asbesto Cemento", "PVC", "HDPE", "Fierro Fundido"],
              "AS": ["PVC", "Hormigón Simple", "Cemento Comprimido", "HDPE", "Hormigón Armado"]}
emb = []
for r in ["AP", "AS"]:
    a = pd.read_csv(AUD[r])
    obj = a.fallas.sum()
    paso = lambda nombre, n: emb.append({"red": r, "paso": nombre, "fallas": int(n), "pct_de_objetivo": round(100 * n / obj, 1)})
    if r == "AP":
        emb.append({"red": r, "paso": "Registros PR013 AP brutos (Hito 3, no verificable con estos archivos)", "fallas": 457679, "pct_de_objetivo": np.nan})
    paso("Fallas OBJETIVO (filtro de empresas, tipología y duplicados)", obj)
    for cod, nom in [(1, "− sin tramo asignado"), (2, "− capa sin atributos (conducción / colector unitario)"),
                     (3, "− tramo sin diámetro o longitud"), (4, "− tramo sin año de instalación"),
                     (5, "− falla anterior al tramo del catastro (renovación sin catastro previo)")]:
        n = a.loc[a.criterio_cod == cod, "fallas"].sum()
        if n: paso(nom, -n)
    entra = a.loc[a.criterio_cod == 6, "fallas"].sum(); paso("= Entran al panel", entra)
    excl = a.loc[(a.criterio_cod == 6) & (a.particion == "excluido"), "fallas"].sum(); paso("− empresa-año excluidos (> 10% sin tramo)", -excl)
    p = P[r]; p_ok = p[p.particion != "excluido"]
    fuera_mat = p_ok.loc[~p_ok.material_grupo.isin(mat_modelo[r]), "n_fallas"].sum()
    paso("− material fuera del modelo (Otros / Desconocido)", -fuera_mat)
    paso("= Disponibles para modelar", p_ok.loc[p_ok.material_grupo.isin(mat_modelo[r]), "n_fallas"].sum())
emb = pd.DataFrame(emb); guardar(emb, "T0_1_embudo_fallas.csv")

# ---------------------------------------------------------------- 0.2 ¿Pérdida pareja?
perd = []
for r in ["AP", "AS"]:
    a = pd.read_csv(AUD[r]); a["entra"] = a.criterio_cod == 6
    g = a.groupby(["empresa", "anio", "entra"]).fallas.sum().unstack(fill_value=0)
    g.columns = ["no_entra", "entra"]; g = g.reset_index()
    g["pct_entra"] = 100 * g.entra / (g.entra + g.no_entra); g["red"] = r
    perd.append(g)
    # criterio dominante de pérdida por empresa
perd = pd.concat(perd)
tab_pct = perd.pivot_table(index=["red", "empresa"], columns="anio", values="pct_entra").round(1).reset_index()
guardar(tab_pct, "T0_2_pct_fallas_que_entran_empresa_anio.csv")

test = []
for r in ["AP", "AS"]:
    g = perd[perd.red == r]
    for dim in ["empresa", "anio"]:
        ct = g.groupby(dim)[["entra", "no_entra"]].sum().values
        chi2, pval, dof, _ = chi2_contingency(ct)
        v = np.sqrt(chi2 / (ct.sum() * (min(ct.shape) - 1)))
        rng = g.groupby(dim).apply(lambda x: 100 * x.entra.sum() / (x.entra.sum() + x.no_entra.sum()))
        test.append({"red": r, "dimension": dim, "chi2": round(chi2), "p_valor": pval, "v_cramer": round(v, 3),
                     "pct_entra_min": round(rng.min(), 1), "grupo_min": rng.idxmin(), "pct_entra_max": round(rng.max(), 1)})
test = pd.DataFrame(test); guardar(test, "T0_3_test_perdida_no_aleatoria.csv")

crit = []
for r in ["AP", "AS"]:
    a = pd.read_csv(AUD[r]); a = a[a.criterio_cod != 6]
    c = a.groupby(["empresa", "criterio_cod"]).fallas.sum().unstack(fill_value=0)
    tot = pd.read_csv(AUD[r]).groupby("empresa").fallas.sum()
    c = (100 * c.div(tot, axis=0)).round(1); c.columns = [f"pct_criterio_{k}" for k in c.columns]
    c["red"] = r; crit.append(c.reset_index())
crit = pd.concat(crit); guardar(crit, "T0_4_perdida_por_criterio_empresa.csv")

# ---------------------------------------------------------------- 0.3 Fallas/km-año por año calendario
tasas = []
for r in ["AP", "AS"]:
    p = P[r]
    for por, cols_g in [("empresa", ["empresa", "anio"]), ("empresa_material", ["empresa", "material_grupo", "anio"])]:
        g = p.groupby(cols_g).agg(km_anio=("longitud_m", lambda x: x.sum() / 1000), fallas=("n_fallas", "sum")).reset_index()
        g["fallas_por_km_anio"] = g.fallas / g.km_anio; g["red"] = r; g["nivel"] = por
        tasas.append(g)
tasas = pd.concat(tasas)
excl = {(r, e, y) for r, p in P.items() for (e, y) in p.loc[p.particion == "excluido", ["empresa", "anio"]].drop_duplicates().itertuples(index=False)}
tasas["empresa_anio_excluido"] = [(r, e, y) in excl for r, e, y in zip(tasas.red, tasas.empresa, tasas.anio)]
guardar(tasas.round(4), "T0_5_fallas_por_km_anio.csv")

colores = dict(zip(EMP_ORDEN, ["#1f4e79", "#c55a11", "#548235", "#7f6000", "#7030a0"]))
for r, fig_id in [("AP", "F0_1"), ("AS", "F0_2")]:
    t = tasas[(tasas.red == r) & (tasas.nivel == "empresa")]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for e in EMP_ORDEN:
        s = t[t.empresa == e].sort_values("anio")
        ok = ~s.empresa_anio_excluido
        ax.plot(s.anio[ok], s.fallas_por_km_anio[ok], marker="o", ms=3.5, color=colores[e], label=NOMBRE[e])
        if (~ok).any():
            ax.plot(s.anio[~ok], s.fallas_por_km_anio[~ok], marker="o", ms=3.5, ls="none", mfc="white", color=colores[e])
    if r == "AS":
        ax.axvline(2020.5, color="grey", lw=0.8, ls="--")
        ax.text(2020.6, 0.08, "Desde 2021: código de tramo\nobligatorio en PR013 AS", fontsize=7, va="bottom", color="grey")
    ax.set_xlabel("Año"); ax.set_ylabel("Fallas por km-año")
    ax.set_ylim(bottom=0); ax.legend(frameon=False, fontsize=7.5, ncol=2)
    fig.tight_layout(); fig.savefig(OUT + f"{fig_id}_fallas_km_anio_{r}.png", dpi=220); plt.close(fig)

# Aguas Andinas AS por material, índice 2019 = 1
t = tasas[(tasas.red == "AS") & (tasas.nivel == "empresa_material") & (tasas.empresa == "AGUAS ANDINAS")]
t = t[t.material_grupo.isin(mat_modelo["AS"])]
fig, ax = plt.subplots(figsize=(6.2, 3.6))
for m in mat_modelo["AS"]:
    s = t[t.material_grupo == m].sort_values("anio")
    if s.empty or s.km_anio.min() < 50 or not (s.anio == 2019).any(): continue
    base = s.loc[s.anio == 2019, "fallas_por_km_anio"].iloc[0]
    ax.plot(s.anio, s.fallas_por_km_anio / base, marker="o", ms=3.5, label=m)
ax.axvline(2020.5, color="grey", lw=0.8, ls="--"); ax.axhline(1, color="grey", lw=0.5)
ax.set_xlabel("Año"); ax.set_ylabel("Fallas por km-año (2019 = 1)"); ax.legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig(OUT + "F0_3_aguas_andinas_AS_por_material.png", dpi=220); plt.close(fig)

# Método de asignación AS por año (evidencia del cambio de formato). Necesita el archivo opcional de asignación
# falla-tramo (datos/prediccion/opcionales); si no está, la tabla T0_6 se omite y el resto de la fase sigue igual.
if pathlib.Path(ASIG["AS"]).exists():
    asg = pd.read_parquet(ASIG["AS"], columns=["empresa", "anio", "metodo"])
    m = asg.groupby(["empresa", "anio", "metodo"]).size().unstack(fill_value=0)
    m["eventos"] = m.sum(axis=1); m["pct_por_codigo"] = (100 * m.get("codigo", 0) / m.eventos).round(1)
    guardar(m.reset_index(), "T0_6_asignacion_AS_metodo_empresa_anio.csv")
else:
    print("Aviso: sin datos/prediccion/opcionales/asignacion_AS.parquet; se omite T0_6.")

# ---------------------------------------------------------------- 0.4 Tramos con problemas
prob = []
for r in ["AP", "AS"]:
    p = P[r]; base = p[(p.anio == 2025) & (p.orden_generacion == 0)]
    km = lambda m: base.loc[m, "longitud_m"].sum() / 1000
    tot = km(base.index == base.index)
    for nombre, mask in [
        ("Año de instalación sospechoso (marca del panel)", base.anio_instalacion_sospechoso),
        ("Material imputado", base.material_imputado.astype(bool)),
        ("Material desconocido (sin imputar)", base.material_grupo == "Desconocido"),
        ("Edad negativa", base.edad < 0),
        ("Edad mayor a 120 años", base.edad > 120),
        ("Instalado antes de 1900", base.anio_instalacion < 1900),
        ("Asbesto cemento instalado desde 2001 (prohibido, D.S. 656/2000)", (base.material_grupo == "Asbesto Cemento") & (base.anio_instalacion >= 2001))]:
        prob.append({"red": r, "problema": nombre, "tramos": int(mask.sum()), "km": round(km(mask), 0),
                     "pct_km_red": round(100 * km(mask) / tot, 2)})
    a = pd.read_csv(AUD[r])
    prob.append({"red": r, "problema": "Fallas anteriores al año de instalación del tramo (fallas, no tramos)",
                 "tramos": int(a.loc[a.criterio_cod == 5, "fallas"].sum()), "km": np.nan, "pct_km_red": np.nan})
prob = pd.DataFrame(prob); guardar(prob, "T0_7_tramos_con_problemas.csv")

# Años de relleno (misma regla que el Rmd: > 3% de la red y > 10 veces la mediana de ±5 años)
rel = []
for r in ["AP", "AS"]:
    b = P[r][(P[r].anio == 2025) & (P[r].orden_generacion == 0)]
    for e, g in b.groupby("empresa"):
        km = g.groupby("anio_instalacion").longitud_m.sum() / 1000
        km = km.reindex(range(km.index.min(), km.index.max() + 1), fill_value=0)
        for y, v in km.items():
            vec = km.loc[max(km.index.min(), y - 5):min(km.index.max(), y + 5)].drop(y)
            if v / km.sum() > 0.03 and v > 10 * max(vec.median(), 1e-9):
                rel.append({"red": r, "empresa": e, "anio_instalacion": y, "km": round(v), "pct_red_empresa": round(100 * v / km.sum(), 1),
                            "km_mediana_vecinos": round(vec.median(), 1)})
guardar(pd.DataFrame(rel), "T0_8_anios_instalacion_relleno.csv")

print(emb.to_string()); print(test.to_string()); print(crit.to_string()); print(prob.to_string()); print(pd.DataFrame(rel).to_string())
print(tab_pct.to_string())
