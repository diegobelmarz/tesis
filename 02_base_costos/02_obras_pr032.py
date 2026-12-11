"""
Paso 02.2 — Obras de reposición de redes del PR032001 (autocontrol de los Planes de Desarrollo) y costo por metro.

De dónde sale el CAPEX
  El PR032001 es lo que cada empresa informa a la SISS sobre las obras que ejecuta. Lo prefiero al PR047001 (lo que
  comprometen en el Plan de Desarrollo) porque el modelo de costos necesita lo que cuesta reponer de verdad, no lo
  que se promete. Acordé con el supervisor (R. Farías, nov-2026) estas reglas:

  1. Solo Tipo de Inversión 2 (Reposición, propia). Las de capacidad (obras nuevas por crecimiento) no son reposición.
     El Tipo 8 (reposición con aportes de terceros) no aparece en las cinco empresas.
  2. Solo redes: obra tipo 803 (distribución AP) y 903 (recolección AS). Agrego la 802 porque Essbio informa casi
     todos sus reemplazos de red AP con ese código; su costo (6,9 UF/m) es similar al resto, así que lo trato como un
     error de codificación de la empresa (criterio del supervisor: "si los valores te dan consistentes, inclúyelos").
  3. Una fila por obra. La misma glosa se repite en cada reporte trimestral con el mismo monto y longitud (las metas
     del PD son anuales); si sumara los reportes, una obra contaría hasta cinco veces. Me quedo con el último reporte.
  4. Costo unitario = monto efectivo / longitud, solo con obras terminadas (avance 100 %), de 48 m o más (bajo 48 m
     la SISS lo considera reparación: Ord. SISS 2354/2020 y Res. Ex. 1464/2019), sin glosas que no son reemplazo
     de tubería (inspección, diseño, arranques, cámaras) y con UF/m entre 1 y 100 (fuera de eso es un error de dígitos).

Qué omití y por qué
  - No crucé las obras con los tramos del catastro: el Código Obra NBI viene en menos del 1 % de las filas. Por eso el
    costo es por empresa y red, no por tramo.
  - El diámetro y el material nuevo los leo del texto de la glosa cuando aparecen (sirve para una curva de costo por
    diámetro a futuro), pero con tan pocas obras con diámetro no los uso todavía en el modelo.

Uso:     python 02_base_costos/02_obras_pr032.py
Entrada: datos/costos/PR032001_<ventana>.xlsx
Salida:  resultados/costos/obras_pr032.parquet  (una fila por obra, con valida_costo y el motivo si no entra)
"""
# %%
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from comun import emp_de  # noqa: E402
import pandas as pd  # noqa: E402

RED_POR_OBRA = {803: "AP", 802: "AP", 903: "AS"}
NO_ES_REEMPLAZO = r"INSPECCI|FILMACI|DISEÑO|REPARACI|ARRANQUE|C[AÁ]MARA|PACKER"


def diametro_de_glosa(texto):
    """Busca un diámetro en mm en el texto libre de la glosa ("D=200 mm", "DN 160", "Ø 315", "250 MM")."""
    s = texto.upper().replace(",", ".")
    for patron in [r"\bD\s*N?\s*=?\s*(\d{2,4})\s*(?:MM|M\b)?", r"DN\s*(\d{2,4})", r"Ø\s*=?\s*(\d{2,4})", r"(\d{2,4})\s*MM"]:
        m = re.search(patron, s)
        if m and 40 <= float(m.group(1)) <= 2000:
            return float(m.group(1))
    return float("nan")


def motivo_exclusion(r):
    """Primera regla que no cumple la obra (vacío si entra al costo por metro)."""
    if r.no_es_reemplazo:
        return "no es reemplazo de tubería (inspección, diseño, reparación, arranque, cámara o packer)"
    if not r.avance == 100:
        return "obra no terminada (avance distinto de 100 %)"
    if r.longitud_m < 48:
        return "menos de 48 m: la SISS lo considera reparación"
    if not (1 <= r.uf_m <= 100):
        return "costo unitario fuera de 1-100 UF/m"
    return ""


# %%
if __name__ == "__main__":
    df = pd.read_excel(C.PR032)
    d = df[df["Tipo Inversion"].eq(2) & df["Obra Tipo"].isin(RED_POR_OBRA)].copy()
    d["empresa"] = d["Razon Social"].map(emp_de)
    d = d[d.empresa.notna()]
    d["red"] = d["Obra Tipo"].map(RED_POR_OBRA)
    d["periodo"] = d["Periodo Informado"]
    d["anio"] = d.periodo // 100
    d["desc"] = d["Descripcion Glosa Nopd"].fillna("").str.strip()
    d["obs"] = d["Observacion"].fillna("").str.strip()
    n_filas = len(d)

    # Regla 3: una fila por obra (la misma obra = misma glosa, obra tipo, textos, longitud y monto) -> último reporte
    llave = ["empresa", "Cod Glosa", "Obra Tipo", "desc", "obs", "Longitud", "Monto Efectivo"]
    d = d.sort_values("periodo").groupby(llave, dropna=False, as_index=False).last()

    texto = (d.desc + " " + d.obs).str.upper()
    d["no_es_reemplazo"] = texto.str.contains(NO_ES_REEMPLAZO)
    d["diametro_mm"] = [diametro_de_glosa(a + " " + b) for a, b in zip(d.desc, d.obs)]
    d["material_nuevo"] = pd.Series(pd.NA, index=d.index, dtype="object")
    d.loc[texto.str.contains(r"HDPE|PEAD|POLIETILENO|PE ?100"), "material_nuevo"] = "HDPE"
    d.loc[texto.str.contains(r"PVC|P\.V\.C"), "material_nuevo"] = "PVC"
    d["uf_m"] = d["Monto Efectivo"] / d["Longitud"].where(d["Longitud"] > 0)

    o = d.rename(columns={"Cod Glosa": "cod_glosa", "Obra Tipo": "obra_tipo", "Avance Fisico": "avance",
                          "Longitud": "longitud_m", "Monto Efectivo": "monto_uf"})
    o["motivo_exclusion"] = [motivo_exclusion(r) for r in o.itertuples()]
    o["valida_costo"] = o.motivo_exclusion.eq("")
    cols = ["empresa", "red", "anio", "periodo", "cod_glosa", "obra_tipo", "desc", "obs", "avance", "longitud_m", "monto_uf",
            "uf_m", "diametro_mm", "material_nuevo", "no_es_reemplazo", "valida_costo", "motivo_exclusion"]
    C.RES_COSTOS.mkdir(parents=True, exist_ok=True)
    o[cols].to_parquet(C.RES_COSTOS / "obras_pr032.parquet", index=False)

    print(f"PR032: {n_filas} filas de reposición de redes -> {len(o)} obras; {int(o.valida_costo.sum())} válidas para el costo por metro")
    print(o.motivo_exclusion.replace("", "(entra)").value_counts().to_string())
