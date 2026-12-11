"""
Paso 01.1 — Revisar y preparar la base de datos de predicción (panel tramo-año).

Qué hace
  1. Revisa que cada panel cumpla el contrato de datos de docs/02_bd_prediccion.md: columnas, tipos, llave única,
     años dentro de la ventana y partición entrenamiento/validación coherente con el último año.
  2. Convierte el panel de parquet a csv.gz, que es lo que lee la cadena en R (en este computador R no tiene el
     paquete arrow, y data.table lee csv.gz muy rápido).

Por qué lo hago así
  El panel es la única entrada del modelo de predicción. Si un año alguien lo regenera con una columna renombrada
  o con la partición mal puesta, el Rmd falla a la mitad o, peor, corre y entrega curvas equivocadas. Prefiero
  que falle aquí, al principio, con un mensaje que diga qué está mal.

Uso (desde la raíz del repositorio):  python 01_prediccion_fallas/01_preparar_panel.py
Entrada:  datos/prediccion/panel_{AP,AS}_<ventana>_imputado.parquet
Salida:   datos/prediccion/csv/panel_{AP,AS}_<ventana>_imputado.csv.gz
"""
# %%
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

# Columnas que usa la cadena en R y el modelo de costos. Las demás del panel se conservan pero no se exigen.
COLUMNAS = {
    "red": "texto, AP o AS", "empresa": "texto en mayúsculas (AGUAS ANDINAS, ESSBIO, ...)",
    "ID_Tramo": "código del tramo en el catastro NBI", "orden_generacion": "0 = tubo vigente; 1, 2... = tubos anteriores del mismo tramo",
    "anio": "año calendario", "particion": "entrenamiento / validacion / excluido",
    "n_fallas": "fallas del tubo en el año (variable a predecir)", "edad": "anio - anio_instalacion",
    "anio_instalacion": "año de instalación del catastro", "material_grupo": "material agrupado",
    "diametro_mm": "diámetro nominal", "longitud_m": "largo del tramo (exposición)",
    "anio_instalacion_sospechoso": "marca de año de instalación dudoso", "material_imputado": "material completado por imputación",
}

# %%
def revisar(red):
    ruta = C.PANEL[red]
    if not ruta.exists():
        sys.exit(f"Falta {ruta}. Ver docs/02_bd_prediccion.md para saber qué archivo dejar ahí.")
    faltan = [c for c in COLUMNAS if c not in pq.ParquetFile(ruta).schema_arrow.names]
    if faltan:
        sys.exit(f"{ruta.name}: faltan las columnas {faltan}. Contrato en docs/02_bd_prediccion.md.")
    d = pd.read_parquet(ruta, columns=list(COLUMNAS))
    problemas = []
    if set(d.red.astype(str).unique()) != {red}:
        problemas.append(f"la columna red trae {sorted(d.red.astype(str).unique())}")
    if d.duplicated(["empresa", "ID_Tramo", "orden_generacion", "anio"]).any():
        problemas.append("hay filas repetidas para empresa + ID_Tramo + orden_generacion + anio")
    if d.anio.min() < C.ANIO_INICIO_PANEL or d.anio.max() != C.ANIO_FIN_PANEL:
        problemas.append(f"años {d.anio.min()}-{d.anio.max()}, pero config dice {C.VENTANA}")
    # La validación es el último año; si no, las métricas del informe no son comparables entre versiones.
    val = d.loc[d.particion.astype(str) == "validacion", "anio"].unique()
    if len(val) != 1 or val[0] != C.ANIO_FIN_PANEL:
        problemas.append(f"la partición 'validacion' debería ser solo {C.ANIO_FIN_PANEL} y es {sorted(val)}")
    if (d.longitud_m <= 0).any():
        problemas.append(f"{int((d.longitud_m <= 0).sum())} filas con longitud nula o negativa")
    if problemas:
        sys.exit(f"{ruta.name} no cumple el contrato:\n  - " + "\n  - ".join(problemas))
    resumen = d.groupby("particion", observed=True).agg(filas=("anio", "size"), fallas=("n_fallas", "sum"))
    print(f"{red}: {len(d):,} filas tubo-año, {d.n_fallas.sum():,} fallas, {d.empresa.nunique()} empresas")
    print(resumen.to_string(), "\n")


def convertir(red):
    src, dst = C.PANEL[red], C.PANEL_CSV[red]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        print(f"{red}: {dst.name} ya está al día")
        return
    pd.read_parquet(src).to_csv(dst, index=False, compression="gzip")
    print(f"{red}: escrito {dst}")


# %%
if __name__ == "__main__":
    for r in C.REDES:
        revisar(r)
        convertir(r)
