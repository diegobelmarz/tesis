"""
Paso 02.3 — Series de datos SISS a formato largo (una fila por serie, hoja, empresa, año y valor).

Qué series uso y para qué (catálogo completo en docs/03_bd_costos.md)
  De las 171 series publicadas por la SISS uso 19. Las que entran al cálculo son:
    0209 reposición de redes ............ tasa de reposición observada (escenario inercial) y criterio C
    0801 sanciones ...................... multa esperada por falla
    0403 continuidad AP, 0424 obstrucciones  reparto de las multas entre AP y AS y número de eventos
    0301, 0305-0310, 0312 ............... línea base financiera, ROA y ROE (rentabilidad proyectada, criterio B)
  Las demás (0103, 0113, 0204, 0313, 0406, 0802, 1101) son de contexto y contraste.

Formato
  Uso el "Formato Actual" (una fila por concesionaria vigente, con las cifras revisadas de 2024-2025).
  Excepción, por el error que encontré en 02.1: el número total de sanciones (0801, hoja "Total Sanciones") lo tomo
  del "Formato Original", sumando las razones sociales que hoy son una sola empresa (Essbio + ESSEL, ESSAL + Suralis).
  Queda guardado como hoja "Total Sanciones (Formato Original)" para que se vea de dónde sale.

Uso:     python 02_base_costos/03_series_siss.py
Entrada: datos/costos/series_siss/*.xlsx  y  datos/costos/series_siss_original/0801*.xlsx
Salida:  resultados/costos/series_siss_largo.parquet
"""
# %%
import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from comun import emp_de  # noqa: E402
import openpyxl  # noqa: E402
import pandas as pd  # noqa: E402

warnings.filterwarnings("ignore")
# Cómo reconozco cada empresa en la columna de nombres (y el total del sector, para contraste)
EMP = [("Aguas Andinas", r"AGUAS ANDINAS"), ("Essbio", r"\bESSBIO"), ("Esval", r"\bESVAL"), ("Suralis", r"SURALIS|\bESSAL\b"),
       ("Aguas del Valle", r"AGUAS DEL VALLE"), ("Total", r"^\s*TOTAL")]
USAR = ["0103", "0113", "0204", "0209", "0301", "0305", "0306", "0307", "0308", "0309", "0310", "0312", "0313",
        "0403", "0406", "0424", "0801", "0802", "1101"]


def es_anio(v):
    try:
        f = float(v)
        return f.is_integer() and 1980 <= f <= 2035
    except (TypeError, ValueError):
        return False


def leer_serie(ruta):
    """Extrae todas las hojas de un Excel de serie. La fila de años es la primera con tres o más años; cada fila con
    el nombre de una de las empresas aporta un valor por año. Si una empresa aparece dos veces en la misma hoja, me
    quedo con la primera fila (en el Formato Actual la segunda suele ser una nota o un subtotal)."""
    filas = []
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        titulo = " ".join(str(v) for r in rows[:3] for v in r if v is not None)[:200]
        col_anio, fila_anio = None, None
        for i, r in enumerate(rows[:15]):
            ys = {j: int(float(v)) for j, v in enumerate(r) if v is not None and es_anio(v)}
            if len(ys) >= 3:
                col_anio, fila_anio = ys, i
                break
        if not col_anio:
            continue
        for r in rows[fila_anio + 1:]:
            nombre = None
            for v in r:
                if isinstance(v, str):
                    nombre = next((nm for nm, pat in EMP if re.search(pat, v.upper())), None)
                    if nombre:
                        break
            if not nombre:
                continue
            for j, y in col_anio.items():
                if j < len(r) and isinstance(r[j], (int, float)):
                    filas.append((ruta.name[:4], ruta.stem[5:], ws.title, titulo, nombre, y, float(r[j])))
    return filas


def total_sanciones_original():
    """Número total de sanciones (0801) desde el Formato Original, sumando las razones sociales de cada empresa."""
    ruta = next(C.SERIES_SISS_ORIGINAL.glob("0801*.xlsx"))
    ws = openpyxl.load_workbook(ruta, read_only=True, data_only=True)["Total Sanciones"]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    i_anio = next(i for i, r in enumerate(rows[:15]) if sum(es_anio(v) for v in r) >= 3)
    anios = {j: int(float(v)) for j, v in enumerate(rows[i_anio]) if es_anio(v)}
    filas = []
    for r in rows[i_anio + 1:]:
        emp = emp_de(r[1]) if isinstance(r[1], str) else None
        if emp:
            filas += [(emp, y, float(r[j])) for j, y in anios.items() if isinstance(r[j], (int, float))]
    t = pd.DataFrame(filas, columns=["empresa", "anio", "valor"]).groupby(["empresa", "anio"], as_index=False).valor.sum()
    t.insert(0, "codigo", "0801")
    t.insert(1, "archivo", ruta.stem[5:] + " (Formato Original)")
    t.insert(2, "hoja", "Total Sanciones (Formato Original)")
    t.insert(3, "titulo", "Número Total de Sanciones, Formato Original, razones sociales sumadas por empresa vigente")
    return t


# %%
if __name__ == "__main__":
    recs = []
    for f in sorted(C.SERIES_SISS.glob("*.xlsx")):
        if f.name[:4] in USAR:
            recs += leer_serie(f)
    d = pd.DataFrame(recs, columns=["codigo", "archivo", "hoja", "titulo", "empresa", "anio", "valor"])
    d = d.drop_duplicates(["codigo", "hoja", "empresa", "anio"], keep="first")
    if C.SERIES_SISS_ORIGINAL.exists():
        d = pd.concat([d, total_sanciones_original()], ignore_index=True)
    else:
        print("Aviso: sin Formato Original, el total de sanciones queda del Formato Actual (ver 02.1).")
    C.RES_COSTOS.mkdir(parents=True, exist_ok=True)
    d.to_parquet(C.RES_COSTOS / "series_siss_largo.parquet", index=False)
    print(f"Series SISS: {len(d):,} valores de {d.codigo.nunique()} series")
    x = d[(d.codigo == "0801") & d.hoja.isin(["Total Sanciones", "Total Sanciones (Formato Original)", "Calidad Servicio"])
          & (d.empresa != "Total") & (d.anio >= 2017)]
    print(x.pivot_table(index=["empresa", "hoja"], columns="anio", values="valor").to_string())
