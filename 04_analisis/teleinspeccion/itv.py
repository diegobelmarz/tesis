"""
Teleinspección (ITV) de colectores — contraste externo del modelo de alcantarillado.

Contexto
  Las empresas deben inspeccionar con cámara (CCTV) una parte de sus colectores cada año; en los Planes de Desarrollo
  el compromiso es en general 1 % anual (Unidad de Concesionarias, SISS). La Unidad Técnica de la SISS me entregó el
  compilado de las respuestas a los oficios N° 720 y NC-3898 (2025-2026): por tramo, la prioridad que le asignó la
  empresa, si se inspeccionó, la nota de condición (NASSCO/PACP o WRC, de 1 = bueno a 5 = muy malo) y la acción
  correctiva. Respondieron con detalle sobre todo Aguas Andinas y Essbio.

Para qué lo uso (y para qué no)
  1. Contraste del modelo AS: si las obstrucciones fueran solo un problema de uso (grasa, toallitas), la nota de
     condición estructural no debería ordenarse con la tasa que predice mi modelo. Mido si los tramos que el modelo
     marca como más riesgosos (λ por metro) salen peor en la cámara (AUC de nota ≥ 4).
  2. Respaldo del supuesto de colapsos en AS: qué parte de los tramos inspeccionados terminan en reposición o reparación.
  No lo uso como costo: el compilado no trae montos ni longitudes inspeccionadas.

Sesgo que hay que tener presente
  No es una muestra al azar: las empresas inspeccionan primero los tramos que más se obstruyen (ranking de la
  empresa). Por eso las proporciones describen a los tramos problemáticos, no a toda la red, y el AUC mide el orden
  DENTRO de ese grupo (un test exigente: ya están todos preseleccionados por fallar mucho).

Uso:     python 04_analisis/teleinspeccion/itv.py
Entrada: datos/complementarios/teleinspeccion/Compilado_final_ITV_Ano3.xlsx, panel AS, insumos λ(edad)
Salidas: resultados/analisis/teleinspeccion/T_itv_*.csv, F_itv_1_nota_por_edad.png
"""
# %%
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config as C  # noqa: E402
from comun import emp_de, estilo_figuras  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import rankdata  # noqa: E402

OUT = C.RES_ANALISIS / "teleinspeccion"
OUT.mkdir(parents=True, exist_ok=True)
plt = estilo_figuras()
ACCION_ESTRUCTURAL = r"REPOSICI|REPARACI|RENOVACI|REHABILITACI|CIPP|CORTE"


def auc(y, s):
    """Probabilidad de que un tramo con nota ≥ 4 tenga mayor puntaje que uno con nota < 4 (0,5 = al azar)."""
    y, s = np.asarray(y, bool), np.asarray(s, float)
    if y.sum() == 0 or (~y).sum() == 0:
        return np.nan
    r = rankdata(s)
    return (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())


# %% 1. Leer y normalizar el compilado
d = pd.read_excel(C.TELEINSPECCION)
d["empresa"] = d.Empresa.map(emp_de)
d = d[d.empresa.notna()].copy()
estado = d["Estado de la inspección (Ejecutada/No ejecutada)"].astype(str).str.strip().str.lower()
d["ejecutada"] = estado.str.startswith("ejecutad")
# La nota viene a veces como número (1-5) y a veces como código PACP de 4 dígitos (p. ej. 5131): el primer dígito es
# la peor nota del tramo. "0" o "0000" = sin defectos. "No factible" = no se pudo inspeccionar.
cal = d["Calificación del tramo (NASSCO O WRC)"].astype(str).str.strip()
d["nota"] = pd.to_numeric(cal.str.extract(r"^([0-5])")[0], errors="coerce")
d.loc[~d.ejecutada, "nota"] = np.nan
d["malo"] = d.nota >= 4
d["accion_estructural"] = d["Acción correctiva"].astype(str).str.upper().str.contains(ACCION_ESTRUCTURAL)
d["ID_Tramo"] = "R-" + d["Código Tramo"].astype(str).str.strip()

res = d.groupby("empresa").agg(tramos_informados=("ID_Tramo", "size"), inspeccionados=("ejecutada", "sum"),
                               con_nota=("nota", "count"), nota_4_o_5=("malo", "sum"),
                               accion_estructural=("accion_estructural", "sum")).reindex(C.EMPRESAS)
res["pct_nota_4_5"] = 100 * res.nota_4_o_5 / res.con_nota
res["pct_accion_estructural"] = 100 * res.accion_estructural / res.inspeccionados
res.round(1).to_csv(OUT / "T_itv_1_resumen_empresa.csv", encoding="utf-8-sig")
print(res.round(1).to_string())

# %% 2. Cruce con el panel AS (red vigente en el año base) y con la tasa predicha
pan = pd.read_parquet(C.PANEL["AS"], columns=["empresa", "ID_Tramo", "anio", "orden_generacion", "edad", "material_grupo",
                                              "diametro_mm", "longitud_m", "n_fallas"])
pan["empresa"] = pan.empresa.astype(str)
hist = pan.groupby(["empresa", "ID_Tramo"], observed=True).n_fallas.sum().rename("fallas_ventana").reset_index()
base = pan[(pan.anio == C.ANIO_BASE) & (pan.orden_generacion == 0)].drop(columns=["anio", "orden_generacion", "n_fallas"])
base = base.merge(hist, on=["empresa", "ID_Tramo"])
base["material_grupo"] = base.material_grupo.astype(str)
ci = pd.read_csv(C.insumos("base") / "AS" / "cohortes_info.csv")
lam = pd.read_csv(C.insumos("base") / "AS" / "lambda_age.csv")
base = base.merge(ci[["cohorte_id", "empresa", "material_grupo", "diametro_mm"]], on=["empresa", "material_grupo", "diametro_mm"], how="left")
base = base.merge(lam[["cohorte_id", "edad", "lambda_per_m"]], on=["cohorte_id", "edad"], how="left")
base["emp"] = base.empresa.map(emp_de)
m = d.merge(base.drop(columns="empresa").rename(columns={"emp": "empresa"}), on=["empresa", "ID_Tramo"], how="left", suffixes=("", "_panel"))
m["calza"] = m.longitud_m.notna()

# El código de Aguas Andinas es un correlativo que podría coincidir por azar: lo valido con el material
# (HS = hormigón simple, PE = HDPE, PVC-AC-otro = PVC, asbesto u otros).
MAT = {"HS": ["Hormigón Simple"], "PE": ["HDPE"], "PVC": ["PVC", "Otros", "Desconocido", "Cemento Comprimido", "Hormigón Armado"]}
def material_coincide(r):
    if not r.calza:
        return np.nan
    t = str(r.Material).upper().replace(" ", "")
    clave = "HS" if t.startswith("HS") else "PE" if t.startswith("PE") else "PVC" if t.startswith("PVC") else None
    return np.nan if clave is None else r.material_grupo in MAT[clave]
m["material_coincide"] = m.apply(material_coincide, axis=1)
cal_t = m.groupby("empresa").agg(informados=("ID_Tramo", "size"), calzan=("calza", "sum"),
                                 material_coincide=("material_coincide", "mean")).reindex(C.EMPRESAS)
cal_t["pct_calza"] = 100 * cal_t.calzan / cal_t.informados
cal_t.round(3).to_csv(OUT / "T_itv_2_cruce_panel.csv", encoding="utf-8-sig")
print(cal_t.round(3).to_string())

# %% 3. ¿Ordena el modelo la condición estructural? (solo tramos inspeccionados, con nota y cruzados)
v = m[m.calza & m.nota.notna() & m.lambda_per_m.notna()].copy()
v["fallas_por_km"] = 1000 * v.fallas_ventana / v.longitud_m
filas = []
for e, g in list(v.groupby("empresa")) + [("4 empresas con cruce exacto", v[v.empresa != "Aguas Andinas"]), ("Todas", v)]:
    if len(g) < 30:
        continue
    filas.append({"grupo": e, "tramos": len(g), "pct_nota_4_5": 100 * g.malo.mean(),
                  "AUC_lambda_modelo": auc(g.malo, g.lambda_per_m), "AUC_edad": auc(g.malo, g.edad),
                  "AUC_fallas_observadas_por_km": auc(g.malo, g.fallas_por_km)})
T3 = pd.DataFrame(filas)
T3.round(3).to_csv(OUT / "T_itv_3_auc_condicion.csv", index=False, encoding="utf-8-sig")
print(T3.round(3).to_string(index=False))

# %% 4. Figura: % de tramos inspeccionados con nota 4-5 según la edad del catastro
v["tramo_edad"] = pd.cut(v.edad, [-1, 20, 40, 60, 80, 200], labels=["0-20", "21-40", "41-60", "61-80", "> 80"])
f = v.groupby(["tramo_edad", "material_grupo"], observed=True).agg(n=("malo", "size"), pct=("malo", "mean")).reset_index()
f = f[f.n >= 20]
fig, ax = plt.subplots(figsize=(6.2, 3.4))
# El eje x usa la posición del tramo de edad (0, 1, 2...) y no su etiqueta: si se grafican las etiquetas como texto,
# matplotlib las ordena según el primer material que aparece y las líneas quedan cruzadas.
etiquetas = list(f.tramo_edad.cat.categories)
for mat, s in f.groupby("material_grupo"):
    s = s.sort_values("tramo_edad")
    ax.plot(s.tramo_edad.cat.codes, 100 * s.pct, marker="o", ms=4, label=f"{mat}")
ultimo = int(f.tramo_edad.cat.codes.max())   # sin tramos vacíos al final del eje
ax.set_xticks(range(ultimo + 1), etiquetas[:ultimo + 1])
ax.set_xlim(-0.3, ultimo + 0.3)
ax.set_xlabel("Edad del colector según el catastro (años)")
ax.set_ylabel("% inspeccionados con nota 4 o 5")
ax.set_ylim(0, 100)
ax.legend(frameon=False, fontsize=7.5, loc="upper left")
fig.savefig(OUT / "F_itv_1_nota_por_edad.png")
f.round(3).to_csv(OUT / "T_itv_4_nota_por_edad_material.csv", index=False, encoding="utf-8-sig")
print(f.round(3).to_string(index=False))

# %% 5. Longitud inspeccionada frente a la red de cada empresa
# La muestra no es al azar: el compilado informa "Obstrucciones al año" de cada tramo (todos con al menos una; Aguas
# Andinas la informa como categoría "Alta"). Por eso el contraste del punto 3 mide el orden DENTRO de tramos ya
# obstruidos, y no permite concluir nada sobre la relación entre obstrucciones y estado estructural en toda la red.
red_km = base.groupby("emp").longitud_m.sum() / 1000
insp = m[m.ejecutada & m.calza].groupby("empresa").agg(tramos=("ID_Tramo", "size"), km_inspeccionados=("longitud_m", lambda x: x.sum() / 1000))
insp["km_red_AS"] = red_km.reindex(insp.index)
insp["pct_red_inspeccionada"] = 100 * insp.km_inspeccionados / insp.km_red_AS
insp["periodo_informado"] = d.groupby("empresa")["Periodo informado"].agg(lambda x: ", ".join(sorted(set(map(str, x)))))
obs = d.groupby("empresa")["Obstrucciones al año"].agg(lambda x: ", ".join(sorted(set(map(str, x)))[:6]))
insp["obstrucciones_informadas"] = obs.reindex(insp.index)
insp.reindex(C.EMPRESAS).round(2).to_csv(OUT / "T_itv_5_km_inspeccionados.csv", encoding="utf-8-sig")
print(insp.reindex(C.EMPRESAS).round(2).to_string())
