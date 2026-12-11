# Inventario del código

| Archivo | Lenguaje | Qué hace | Origen |
|---|---|---|---|
| `config.py`, `comun.py` | Python | Rutas, parámetros y funciones compartidas | Propio |
| `01_prediccion_fallas/01_preparar_panel.py` | Python | Contrato de datos del panel y conversión a csv.gz | Propio |
| `01_prediccion_fallas/02_binomial_negativa.Rmd` | R | Binomial negativa por cohorte y táctica; validación; λ por edad | Adaptado de Jara (2025), `01_modelo_predictivo_glm.Rmd`: reemplacé la lectura del shapefile, del PR013 y el cruce espacial por el panel; pasé de una empresa y AP a cinco empresas y AP/AS; agregué el efecto empresa × año, los años de relleno y los tubos dudosos, el modelo táctico, un motor de estimación propio (θ por verosimilitud perfilada, errores robustos por tubo), la validación, la prueba de ceros, la imputación de edad y el piso |
| `01_prediccion_fallas/03_supervivencia.R` | R | Weibull PH con truncamiento por la izquierda; Random Survival Forest | Propio |
| `01_prediccion_fallas/04_insumos_lcc.R`, `evaluar_lambda.R` | R | Piso, acotamiento y plausibilidad de λ(edad) | Propio |
| `01_prediccion_fallas/correr_prediccion.sh` | Bash | Cadena de predicción completa | Propio |
| `02_base_costos/*.py` | Python | Base de costos desde PR032 y series SISS | Propio |
| `03_modelo_costos/motor.py` | Python | Simulación de la red y costo mínimo | Propio; la formulación de costo mínimo es la de Jara (2025) resuelta por programación dinámica (`docs/formulacion_lcc_jara.md`) |
| `03_modelo_costos/calculo.py`, `0*_*.py` | Python | Costos, equilibrio, rentabilidad, colapso, interfaz estándar | Propio |
| `04_analisis/**` | Python, R, Bash | Tablas y figuras del informe | Propio |
| `05_dashboards/**` | Python, HTML/JS | Dashboards de predicción y costos | Propio |

Los datos de entrada (`datos/`) son de la SISS; el panel tramo-año se describe en `docs/02_bd_prediccion.md`.
