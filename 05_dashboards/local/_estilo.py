"""Nombres y colores compartidos por las dos apps locales."""
ESCENARIOS = {
    "sin_reposicion": "Sin reposición",
    "bajo_05": "Bajo (0,5 %)",
    "promedio_riesgo": "Promedio 2023-2025 (riesgo)",
    "promedio_edad": "Promedio 2023-2025 (edad)",
    "uno_pct": "1 % anual",
    "tarifario": "Tarifario (1,33 %)",
    "necesidad_75": "Necesidad por edad (75 años)",
    "costo_minimo": "Costo mínimo",
    "necesidad_suavizada": "Necesidad por edad suavizada",
}
# Paleta categórica de referencia, en orden fijo: el color sigue al escenario, nunca a su posición en la selección.
PALETA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647", "#7a7a7a"]
COLOR = {ESCENARIOS[k]: PALETA[i] for i, k in enumerate(ESCENARIOS)}
COLOR["Observado 2017-2025"] = "#191919"
DOMINIO = list(COLOR); RANGO = [COLOR[k] for k in DOMINIO]
EMPRESAS = ["Aguas Andinas", "Essbio", "Esval", "Suralis", "Aguas del Valle"]
CURVAS = {"base": "Base (piso 0,87 %, acotada)", "alto": "Alta (solo piso)", "piso0.5": "Piso 0,5 %", "piso1.4": "Piso 1,4 %"}
POR_DEFECTO = ["sin_reposicion", "promedio_riesgo", "tarifario", "necesidad_75"]
