"""
Paso 02.1 — Comparar las series SISS en "Formato Actual" y "Formato Original".

Por qué existe este paso
  La SISS publica las mismas series en dos formatos. El Formato Actual consolida la historia de cada concesionaria
  vigente en una sola fila (ESSAL + Suralis = Suralis); el Formato Original deja una fila por razón social histórica.
  En teoría son equivalentes. Antes de elegir uno, comparo valor por valor las 19 series que uso, para las cinco
  empresas desde 2014, y guardo cada diferencia con su explicación.

Qué encontré (detalle en docs/series_siss.md)
  1. Revisiones de 2024-2025 en finanzas y facturación: el Formato Actual trae la cifra revisada. Diferencias menores.
  2. Serie 0801, hoja "Total Sanciones": en el Formato Actual la fila de Essbio trae en 2015-2020, 2022 y 2024 los
     valores de la fila de Nuevosur del Formato Original (un desfase de filas al armar el archivo), y Suralis tiene
     dos cifras cortadas (2022: 1 en vez de 31; 2024: 2 en vez de 20). Por eso Essbio aparecía con menos sanciones
     totales que sanciones por calidad, lo que es imposible. Es un error del archivo en Formato Actual, no del cálculo.
     Decisión: el número total de sanciones lo tomo del Formato Original (sumando ESSEL a Essbio y ESSAL a Suralis).
     Las demás hojas de 0801 (UTA totales y número por calidad) coinciden en ambos formatos.

Uso:     python 02_base_costos/01_comparar_formatos.py
Salidas: resultados/costos/comparacion_formatos.csv   (resumen por serie y empresa)
         resultados/costos/diferencias_formatos.csv   (cada valor distinto, con ambos valores)
"""
# %%
import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from comun import emp_de  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

warnings.filterwarnings("ignore")  # openpyxl avisa por estilos de los Excel de la SISS; no afecta los datos
SERIES = ["0103", "0113", "0204", "0209", "0301", "0305", "0306", "0307", "0308", "0309", "0310", "0312", "0313",
          "0403", "0406", "0424", "0801", "0802", "1101"]
ANIO_DESDE = 2014
ES_ANIO = re.compile(r"(19|20)\d\d(\.0)?")


# %%
def a_largo(ruta):
    """Lee todas las hojas de un Excel de serie SISS y lo deja en formato largo (hoja, empresa, año, valor).

    Los Excel no tienen un formato fijo: busco la fila de encabezado como la primera con al menos tres años, y la
    columna de nombres como la que dice "Empresa" (en el Formato Actual hay además una columna clave a la izquierda).
    Las razones sociales históricas se mapean a la empresa vigente con comun.emp_de y luego se suman.
    """
    filas = []
    for hoja in pd.ExcelFile(ruta).sheet_names:
        d = pd.read_excel(ruta, sheet_name=hoja, header=None)
        es_enc = d.apply(lambda r: r.astype(str).str.fullmatch(ES_ANIO).sum() >= 3, axis=1)
        if not es_enc.any():
            continue
        h = es_enc.idxmax()
        anios = {j: int(float(v)) for j, v in d.iloc[h].items() if ES_ANIO.fullmatch(str(v))}
        enc_previo = d.iloc[max(h - 1, 0)].astype(str).str.strip()
        col_nombre = next((j for j, v in enc_previo.items() if v == "Empresa"), 1)
        for i in range(h + 1, len(d)):
            emp = emp_de(d.iat[i, col_nombre])
            if emp is None:
                continue
            for j, y in anios.items():
                v = pd.to_numeric(d.iat[i, j], errors="coerce")
                if pd.notna(v) and y >= ANIO_DESDE:
                    filas.append((hoja.strip(), emp, y, float(v)))
    x = pd.DataFrame(filas, columns=["hoja", "empresa", "anio", "valor"])
    # Si una empresa tiene dos filas el mismo año (p. ej. ESSBIO y ESSEL), se suman. En hojas de razones
    # (porcentajes, ROA) eso no debería pasar porque cada razón social cubre años distintos.
    return x.groupby(["hoja", "empresa", "anio"], as_index=False).valor.sum()


def archivo(carpeta, codigo):
    return next(carpeta.glob(f"{codigo}*.xlsx"))


# %%
if __name__ == "__main__":
    if not C.SERIES_SISS_ORIGINAL.exists():
        sys.exit("No está datos/costos/series_siss_original: este paso es opcional y se omite.")
    resumen, difs = [], []
    for cod in SERIES:
        a = a_largo(archivo(C.SERIES_SISS, cod))
        o = a_largo(archivo(C.SERIES_SISS_ORIGINAL, cod))
        # Algunas hojas cambian de nombre entre formatos solo por un espacio ("Incumplimiento Instrucciones")
        a["clave"] = a.hoja.str.replace(" ", "").str.lower()
        o["clave"] = o.hoja.str.replace(" ", "").str.lower()
        m = a.merge(o[["clave", "empresa", "anio", "valor"]], on=["clave", "empresa", "anio"], how="left",
                    suffixes=("_actual", "_original"))
        m["coincide"] = np.isclose(m.valor_actual, m.valor_original, rtol=1e-6)
        m["codigo"] = cod
        for e, g in m.groupby("empresa"):
            resumen.append((cod, e, len(g), int(g.coincide.sum()), int((~g.coincide & g.valor_original.notna()).sum()),
                            int(g.valor_original.isna().sum())))
        difs.append(m[~m.coincide & m.valor_original.notna()])
    r = pd.DataFrame(resumen, columns=["serie", "empresa", "valores_actual", "coinciden", "distintos", "sin_par_en_original"])
    d = pd.concat(difs, ignore_index=True)
    d["diferencia_pct"] = 100 * (d.valor_actual / d.valor_original.replace(0, np.nan) - 1)
    C.RES_COSTOS.mkdir(parents=True, exist_ok=True)
    r.to_csv(C.RES_COSTOS / "comparacion_formatos.csv", index=False)
    d[["codigo", "hoja", "empresa", "anio", "valor_actual", "valor_original", "diferencia_pct"]].to_csv(
        C.RES_COSTOS / "diferencias_formatos.csv", index=False)
    print(r.groupby("serie")[["valores_actual", "coinciden", "distintos"]].sum().to_string())
    s = d[(d.codigo == "0801") & (d.hoja == "Total Sanciones")]
    print("\n0801 'Total Sanciones' distinto entre formatos:\n", s[["empresa", "anio", "valor_actual", "valor_original"]].to_string(index=False))
