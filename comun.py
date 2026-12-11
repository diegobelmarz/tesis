"""
comun.py — Funciones que comparten varios pasos (nombres de empresas, lectura de la base de costos, estilo de figuras).

Lo dejé aparte para no repetir la misma lógica en cada script: si una empresa cambia de razón social
(como ESSAL, que pasó a llamarse Suralis), basta con agregar el nombre aquí.
"""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402

# Nombre en los datos (mayúsculas, con o sin "S.A.") -> nombre que uso en tablas y figuras.
# ESSAL es la razón social anterior de Suralis (hasta 2022). ESSEL se fusionó con Essbio; en las series SISS
# aparece como fila propia en algunos años y se suma a Essbio (ver docs/series_siss.md).
NOMBRE_EMP = {"AGUAS ANDINAS": "Aguas Andinas", "ESSBIO": "Essbio", "ESSEL": "Essbio", "ESVAL": "Esval",
              "SURALIS": "Suralis", "ESSAL": "Suralis", "AGUAS DEL VALLE": "Aguas del Valle"}


def emp_de(texto):
    """Devuelve el nombre estándar de una de las cinco empresas, o None si el texto es de otra empresa."""
    s = str(texto).upper().strip()
    return next((v for k, v in NOMBRE_EMP.items() if s.startswith(k)), None)


def leer_bd(tabla, ruta=None):
    """Lee una tabla de la base de costos (db/costos.sqlite)."""
    with sqlite3.connect(ruta or C.BD_COSTOS) as con:
        import pandas as pd
        return pd.read_sql(f"select * from {tabla}", con)


def estilo_figuras():
    """Estilo único para todas las figuras del informe: sin bordes superiores, letra chica, fondo blanco."""
    import matplotlib
    matplotlib.use("Agg")  # sin ventana: las figuras se guardan en archivo
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 220, "savefig.bbox": "tight"})
    return plt


COLOR_EMP = {"Aguas Andinas": "#1f4e79", "Essbio": "#548235", "Esval": "#7f6000", "Suralis": "#7030a0",
             "Aguas del Valle": "#c55a11", "5 empresas": "#404040"}
