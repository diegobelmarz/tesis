# Base de datos del modelo de predicción de fallas

El modelo de predicción tiene una sola entrada: un **panel tramo-año** por red (AP y AS), con una fila por tubo y año
y las fallas que tuvo ese año. Todo lo demás (filtros de modelación, cohortes, curvas λ por edad) lo calcula
`01_prediccion_fallas/` a partir de ese panel.

| Archivo (en `datos/prediccion/`) | Qué es |
|---|---|
| `panel_AP_2017-2025_imputado.parquet` | Panel tramo-año de agua potable (6,46 millones de filas, 45.343 fallas) |
| `panel_AS_2017-2025_imputado.parquet` | Panel tramo-año de alcantarillado (3,52 millones de filas, 265.533 obstrucciones) |
| `auditoria_fallas_{AP,AS}_imputado.csv` | Cada falla del registro y el primer criterio por el que no entra al panel (si no entra) |
| `reporte_auditoria_imputado.md` | Resumen de la auditoría por empresa y año |
| `opcionales/asignacion_{AP,AS}.parquet` | (Opcional) cruce falla-tramo con su método; solo lo usan tablas del capítulo de datos |
| `opcionales/panel_{AP,AS}_2017-2025.parquet` | (Opcional) panel sin imputar con coordenadas; solo para el benchmark con XGBoost |

## Cómo se construye

El panel lo construimos en el proyecto de datos de la SISS en el que participé, a partir de dos protocolos:

1. **Registro de fallas (PR013001), 2017-2025.** Se clasifica cada registro con los códigos oficiales de motivo y
   se deja un registro por evento físico (un corte que afecta varios sectores es una sola falla).
   - **AP:** fallas por desgaste de la red (rotura de matriz). Se excluyen daños de terceros y fuerza mayor: no
     dependen de la edad del tubo y la reposición no los evita (criterio de la Res. Ex. SISS 1464/2019 para el PR048).
   - **AS:** obstrucciones de colector (decisión mía; ver `docs/06_registro_decisiones.md`, N.º 2). Son el evento
     dominante del PR013 de alcantarillado y el que entra a los indicadores de calidad de servicio.
2. **Catastro de infraestructura (PR012001, cartografía NBI), una versión por año.** Da material, diámetro, año de
   instalación, largo y ubicación de cada tramo.
3. **Cruce falla-tramo:** por el código de tramo cuando viene informado y, si no, por cercanía (hasta 20 m; 30 m en
   Esval y Suralis). Desde 2021 el PR013 de AS trae el código del tramo (oficio SISS de octubre de 2020).
4. **Generaciones de tubo:** cuando un tramo se renueva, el tubo antiguo y el nuevo son filas distintas
   (`orden_generacion`), para no atribuirle al tubo nuevo las fallas del viejo.
5. **Imputación** de material y diámetro faltantes (marcada en `material_imputado`, `diametro_imputado`).
6. **Auditoría:** cada falla que no entra al panel queda con su motivo. En AP entra el 93,2 %; en AS el 92,1 %.

Sobre ese panel hice la auditoría de calidad (capítulo de datos del informe, `04_analisis/fase0`): pérdida de fallas
por empresa y año (prueba χ²), años de instalación de relleno, saltos de registro de Aguas Andinas AS, y la exclusión
de los empresa-año con más de 10 % de fallas sin tramo (Suralis 2017-2018 en AP y 2017 en AS).

## Contrato de datos (lo que `01_preparar_panel.py` revisa antes de correr)

Llave única: `empresa + ID_Tramo + orden_generacion + anio`.

| Columna | Tipo | Significado |
|---|---|---|
| `red` | texto | `AP` o `AS` (un archivo por red) |
| `empresa` | texto | En mayúsculas: `AGUAS ANDINAS`, `ESSBIO`, `ESVAL`, `SURALIS`, `AGUAS DEL VALLE` |
| `ID_Tramo` | texto | Código del tramo en el catastro NBI (`R-…`) |
| `orden_generacion` | entero | 0 = tubo vigente; 1, 2… = tubos anteriores del mismo tramo |
| `anio` | entero | Año calendario, de `ANIO_INICIO_PANEL` a `ANIO_FIN_PANEL` (config.py) |
| `particion` | texto | `entrenamiento` (todos los años menos el último), `validacion` (solo el último año), `excluido` (empresa-año con registro incompleto) |
| `n_fallas` | entero | Fallas del tubo en el año: la variable que se predice |
| `edad` | entero | `anio − anio_instalacion` |
| `anio_instalacion` | entero | Año de instalación según el catastro |
| `material_grupo` | texto | AP: Asbesto Cemento, PVC, HDPE, Fierro Fundido, Otros, Desconocido. AS: PVC, Hormigón Simple, Cemento Comprimido, HDPE, Hormigón Armado, Otros, Desconocido |
| `diametro_mm` | número | Diámetro nominal |
| `longitud_m` | número | Largo del tramo; es la exposición del modelo (> 0) |
| `anio_instalacion_sospechoso` | booleano | Año de instalación marcado como dudoso en el catastro |
| `material_imputado` | booleano | El material se completó por imputación |

Si una columna falta, si la partición de validación no es el último año o si hay llaves repetidas, el paso 01.1 se
detiene y dice qué está mal.

## Lo que sale de la predicción hacia el modelo de costos

`01_prediccion_fallas/04_insumos_lcc.R` deja en `resultados/prediccion/insumos_lcc*/{AP,AS}/` (formato común, que
cualquier otro modelo de predicción puede entregar para reemplazar a la binomial negativa):

| Archivo | Columnas | Contenido |
|---|---|---|
| `cohortes_info.csv` | cohorte_id, empresa, material_grupo, diametro_mm, n_tramos, long_total_m, edad_prom, … | Cohortes: empresa × material × diámetro |
| `lambda_age.csv` | cohorte_id, edad, lambda_per_m, lambda_per_km | Fallas esperadas por metro y año a cada edad (0-200), curva base |
| `lambda_age_escenario_alto.csv` | igual | Curva sin acotar (solo piso): escenario alto |
| `edad_inicial.csv` | cohorte_id, edad, long_block_m | Metros de red por cohorte y edad en el año base |
| `rango_edad_observado.csv` | material_grupo, edad_max_obs, … | Hasta qué edad hay datos de cada material |

Una copia de la última corrida está en `datos/respaldo_prediccion/`: el modelo de costos la usa si no se corrió R.
