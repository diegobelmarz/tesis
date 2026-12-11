# Reporte de auditoría del panel tramo-año imputado

Generado con `python -m modules.reporte_panel` a partir de `data/panel/`. Metodología en `specs/panel-tramo-anio/spec.md`.

**Panel imputado.** Igual al panel observado, salvo el material y el diámetro que faltaban y que se completaron con la imputación validada (`specs/imputacion-atributos/spec.md`). Cada celda completada está marcada (`material_imputado`, `diametro_imputado`, `metodo_imputacion`). El panel observado no contiene valores imputados.

**Cómo leerlo.** Cada falla OBJETIVO (la variable a predecir) se clasifica en **un solo criterio**: el primero que no cumple, en el orden de la tabla. Por eso los porcentajes suman 100%. La columna *Dato que lo resolvería* indica qué información de la SISS o del catastro permitiría incorporar esas fallas al modelo. ⚠ marca los empresa-año que quedan fuera del entrenamiento y la validación por tener más de 10% de fallas sin tramo asignado (decisión P-D4): en ellos el panel subestimaría las fallas reales.

## Agua potable (AP)

- Fallas OBJETIVO: **48.656**. Entran al panel: **45.343 (93,2%)**. Entran y además son utilizables para entrenamiento y validación: **44.797 (92,1%)**.
- Gráfico: `auditoria_AP_imputado.png`.

### Por criterio

| Criterio | Fallas | % del total | Dato que lo resolvería |
|---|---|---|---|
| 1. Sin tramo asignado (> 20 m, o > 30 m en ESVAL y SURALIS, y sin código válido) | 1.950 | 4,0% | Coordenadas correctas de la falla y capas de red faltantes |
| 2. Asignada a una capa sin atributos (conducción o colector unitario) | 781 | 1,6% | Tablas NBI de conducciones y Tabla 904 |
| 3. Tramo sin diámetro válido o con longitud nula | 7 | 0,0% | Diámetro y geometría del tramo en el catastro |
| 5. Falla anterior al inicio del tramo en el panel (tramo renovado, sin catastro anterior fechado que la resuelva) | 575 | 1,2% | Catastros NBI de los años anteriores que faltan |
| **6. Entra al panel** | **45.343** | **93,2%** |  |
| ↳ completa | 37.996 | 78,1% |  |
| ↳ material desconocido | 62 | 0,1% | Material del tramo (Tabla 903 en AS) |
| ↳ año de instalación sospechoso | 1.861 | 3,8% | Año de instalación real del tramo |

### % de fallas que entran al panel, por empresa y año

| Empresa | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| Aguas Andinas | 99,1% | 98,0% | 99,3% | 99,0% | 98,7% | 97,4% | 98,6% | 96,2% | 99,6% | 98,4% |
| Aguas del Valle | 89,6% | 81,6% | 84,4% | 88,6% | 88,0% | 91,2% | 88,3% | 94,1% | 92,7% | 88,9% |
| ESSBIO | 98,3% | 97,3% | 97,2% | 98,2% | 97,4% | 96,6% | 97,2% | 95,7% | 96,5% | 97,1% |
| ESVAL | 84,8% | 80,2% | 86,2% | 88,0% | 92,3% | 93,2% | 93,4% | 96,3% | 97,6% | 89,5% |
| SURALIS | 10,7% ⚠ | 57,6% ⚠ | 96,6% | 95,3% | 94,0% | 96,4% | 97,9% | 98,2% | 98,3% | 77,7% |

### Exposición: tramos de red y km

| Tramos de red (km) | Aguas Andinas | Aguas del Valle | ESSBIO | ESVAL | SURALIS |
|---|---|---|---|---|---|
| Red total | 307.523 (12.268 km) | 56.520 (2.342 km) | 217.848 (8.033 km) | 132.268 (5.803 km) | 51.984 (2.453 km) |
| Excluido: sin diámetro válido | 0 (0 km) | 0 (0 km) | 0 (0 km) | 1.808 (59 km) | 0 (0 km) |
| Excluido: sin año de instalación válido | 0 (0 km) | 163 (12 km) | 17 (1 km) | 3.863 (206 km) | 130 (6 km) |
| En el panel | 307.523 (12.268 km) | 56.357 (2.330 km) | 217.831 (8.033 km) | 126.597 (5.539 km) | 51.854 (2.447 km) |
| En el panel: material desconocido | 0 (0 km) | 0 (0 km) | 0 (0 km) | 3.780 (131 km) | 0 (0 km) |
| En el panel: año de instalación sospechoso | 0 (0 km) | 0 (0 km) | 0 (0 km) | 0 (0 km) | 23.174 (1.141 km) |
| En el panel: material imputado | 0 (0 km) | 0 (0 km) | 0 (0 km) | 0 (0 km) | 1 (0 km) |

## Alcantarillado (AS)

- Fallas OBJETIVO: **288.323**. Entran al panel: **265.533 (92,1%)**. Entran y además son utilizables para entrenamiento y validación: **265.121 (92,0%)**.
- Gráfico: `auditoria_AS_imputado.png`.

### Por criterio

| Criterio | Fallas | % del total | Dato que lo resolvería |
|---|---|---|---|
| 1. Sin tramo asignado (> 20 m, o > 30 m en ESVAL y SURALIS, y sin código válido) | 7.525 | 2,6% | Coordenadas correctas de la falla y capas de red faltantes |
| 2. Asignada a una capa sin atributos (conducción o colector unitario) | 13.695 | 4,7% | Tablas NBI de conducciones y Tabla 904 |
| 3. Tramo sin diámetro válido o con longitud nula | 135 | 0,0% | Diámetro y geometría del tramo en el catastro |
| 4. Tramo sin año de instalación válido | 1 | 0,0% | Año de instalación del tramo en el catastro |
| 5. Falla anterior al inicio del tramo en el panel (tramo renovado, sin catastro anterior fechado que la resuelva) | 1.434 | 0,5% | Catastros NBI de los años anteriores que faltan |
| **6. Entra al panel** | **265.533** | **92,1%** |  |
| ↳ completa | 252.985 | 87,7% |  |

### % de fallas que entran al panel, por empresa y año

| Empresa | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| Aguas Andinas | 89,4% | 90,6% | 89,9% | 91,0% | 92,4% | 90,7% | 90,3% | 90,2% | 87,9% | 90,1% |
| Aguas del Valle | 90,8% | 90,7% | 92,3% | 94,9% | 96,9% | 97,3% | 98,0% | 97,4% | 99,8% | 95,5% |
| ESSBIO | 95,6% | 94,7% | 95,1% | 94,9% | 96,0% | 94,0% | 93,3% | 93,7% | 94,5% | 94,6% |
| ESVAL | 93,9% | 93,5% | 92,9% | 92,8% | 95,9% | 96,6% | 97,4% | 99,0% | 99,7% | 95,7% |
| SURALIS | 13,9% ⚠ | 94,9% | 85,3% | 89,3% | 94,8% | 96,4% | 95,6% | 90,2% | 97,2% | 83,2% |

### Exposición: tramos de red y km

| Tramos de red (km) | Aguas Andinas | Aguas del Valle | ESSBIO | ESVAL | SURALIS |
|---|---|---|---|---|---|
| Red total | 140.717 (8.217 km) | 37.110 (1.982 km) | 114.718 (6.299 km) | 88.224 (4.420 km) | 37.313 (2.108 km) |
| Excluido: sin diámetro válido | 0 (0 km) | 57 (3 km) | 0 (0 km) | 1.753 (54 km) | 1 (0 km) |
| Excluido: sin año de instalación válido | 2 (0 km) | 201 (13 km) | 0 (0 km) | 2.888 (156 km) | 191 (18 km) |
| En el panel | 140.715 (8.217 km) | 36.852 (1.967 km) | 114.718 (6.299 km) | 83.583 (4.210 km) | 37.121 (2.090 km) |
| En el panel: material imputado | 909 (63 km) | 0 (0 km) | 0 (0 km) | 18.479 (913 km) | 0 (0 km) |

## Datos que enriquecerían el modelo

Fallas OBJETIVO que cada dato permitiría incorporar al panel, o mejorar si ya entran con información deficiente (material desconocido, año sospechoso o empresa-año excluido).

| Dato | AP | AS |
|---|---|---|
| Tablas NBI de conducciones y Tabla 904 | 781 | 13.695 |
| Coordenadas correctas de la falla y capas de red faltantes | 1.950 | 7.525 |
| Material real del tramo (hoy imputado) | 0 | 5.515 |
| Catastros NBI de los años anteriores que faltan | 575 | 1.434 |
| Año de instalación real del tramo | 1.861 | 0 |
| Coordenadas confiables en los empresa-año excluidos | 546 | 412 |
| Diámetro y geometría del tramo en el catastro | 7 | 135 |
| Material del tramo (Tabla 903 en AS) | 62 | 0 |
| Año de instalación del tramo en el catastro | 0 | 1 |
