# Predicción de fallas y costos de reposición de redes sanitarias

Código de la memoria «Modelación predictiva de fallas y optimización de costos de reposición en redes de agua potable
y aguas servidas en empresas sanitarias de Chile» (Diego Belmar Zúñiga, Ingeniería Civil Industrial, Universidad de
Chile), desarrollada en el Área de Estudios y Normas de la Superintendencia de Servicios Sanitarios (SISS).

Cinco empresas: Aguas Andinas, Essbio, Esval, Suralis y Aguas del Valle. Dos redes: agua potable (AP) y aguas servidas (AS).

## Qué es

Una herramienta paramétrica en dos piezas, cada una con su propia base de datos de entrada:

```
datos/prediccion/  panel tramo-año 2017-2025 (PR012 + PR013)         ┐
                     │                                               │ cada año se reemplazan
                     ▼                                               │ estos archivos y se
01_prediccion_fallas   binomial negativa por cohorte -> λ(edad)      │ cambia config.py
                     │                                               │
datos/costos/      PR032001 + series SISS                            │
                     │                                               ┘
                     ▼
02_base_costos         costo por metro, costo por evento, multas, tasas, finanzas -> db/costos.sqlite
                     │
                     ▼
03_modelo_costos       simulación 75 años por escenario -> OPEX, CAPEX, valor presente, costo mínimo,
                       rentabilidad proyectada y criterios de colapso
                     │
                     ▼
04_analisis            tablas y figuras de cada capítulo del informe     05_dashboards   predicción y costos
```

- **Parámetros**: todos en `config.py` (años, tasa de descuento, horizontes, vida útil, umbrales).
- **Supuestos**: `docs/05_supuestos.md` dice cuáles acordé con la SISS, cuáles son decisiones mías y cuáles vienen de la
  regulación o la literatura.
- **Actualizar con datos nuevos**: `docs/04_actualizacion_anual.md`.

## Cómo correrlo (VS Code)

Guía completa, paso a paso, en `docs/01_guia_ejecucion.md`. Resumen:

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
Rscript instalar_paquetes.R                            # solo si vas a correr la predicción (paso 01)

bash correr_todo.sh                   # pasos 02 y 03 (~10 min); la predicción usa el respaldo de datos/respaldo_prediccion
bash correr_todo.sh --con-prediccion  # además corre la predicción en R desde el panel (~20 min, ~6 GB de RAM)
```

Cada script de Python también se puede correr solo (botón ▷ de VS Code) o por celdas (`# %%`), en el orden de la tabla.

### Tablas y figuras del informe, en orden

```bash
bash correr_informe.sh               # ~15 min, solo Python: todo el capítulo 7 salvo la Tabla 7.3, y la mayoría de los anexos
bash correr_informe.sh --completo    # además las corridas largas en R (varias horas, ~6 GB de RAM)
```

Deja cada tabla y figura en `resultados/informe/` con el número que lleva en el informe (por ejemplo,
`08_Tabla_7.5__T7_1_vp_escenarios.csv`) y un índice, `resultados/informe/LEEME.md`, que dice de qué script sale cada una
y si se generó. El mapa completo, con lo que necesita cada una, está en `docs/10_mapa_informe.md`. En Windows, corre los
`.sh` desde una terminal Git Bash de VS Code.

## Pasos

| Paso | Script | Qué hace | Salida |
|---|---|---|---|
| 01.1 | `01_prediccion_fallas/01_preparar_panel.py` | Revisa el contrato de datos del panel y lo deja en csv.gz para R | `datos/prediccion/csv/` |
| 01.2 | `01_prediccion_fallas/02_binomial_negativa.Rmd` | Binomial negativa por cohorte con la edad; validación 2025; λ por cohorte y edad | `resultados/prediccion/nb/` |
| 01.3 | `01_prediccion_fallas/03_supervivencia.R` | Weibull PH (forma por material) y, opcional, Random Survival Forest | `resultados/prediccion/supervivencia/` |
| 01.4 | `01_prediccion_fallas/04_insumos_lcc.R` | Piso de envejecimiento y acotamiento: insumos del modelo de costos | `resultados/prediccion/insumos_lcc*/` |
| 02.1 | `02_base_costos/01_comparar_formatos.py` | Compara las series SISS en sus dos formatos | `resultados/costos/` |
| 02.2 | `02_base_costos/02_obras_pr032.py` | Obras de reposición del PR032001 y costo por metro | `resultados/costos/obras_pr032.parquet` |
| 02.3 | `02_base_costos/03_series_siss.py` | 19 series SISS a formato largo | `resultados/costos/series_siss_largo.parquet` |
| 02.4 | `02_base_costos/04_construir_bd.py` | Base de costos que lee el modelo | `db/costos.sqlite`, `db/costos.xlsx` |
| 03.0 | `03_modelo_costos/00_observado.py` | Lo observado 2017-2025; largo de tramos; θ | `resultados/modelo/` |
| 02.5 | `02_base_costos/05_bbdd_completa.py` | Base completa en tres capas con diccionario (entregable) | `db/bbdd_costos_v1.xlsx`, `.sqlite` |
| 03.1 | `03_modelo_costos/01_escenarios.py` | Simulación física por escenario y curva; grilla del costo mínimo | `fisico_*.parquet` |
| 03.2 | `03_modelo_costos/02_costos.py` | OPEX, CAPEX y valor presente (35, 50 y 75 años; con y sin multas) | `costos_anuales`, `vp_escenarios` |
| 03.3 | `03_modelo_costos/03_equilibrio.py` | Costo por falla que haría óptimo reponer como hoy; reposición óptima según k | `equilibrio`, `reposicion_optima_vs_k` |
| 03.4 | `03_modelo_costos/04_rentabilidad.py` | ROA y márgenes proyectados, tendencia + delta | `rentabilidad.parquet` |
| 03.5 | `03_modelo_costos/05_colapso.py` | Criterios de colapso A (valor presente), B (rentabilidad) y C (% de la red sobre la vida útil; razón de reposición como complemento) | `colapso_*.csv` |
| 03.6 | `03_modelo_costos/06_proyeccion_externa.py` | Formato estándar de proyección; valoriza proyecciones de otros modelos | `proyeccion_estandar.csv` |
| 03.7 | `03_modelo_costos/07_exportar_dashboards.py` | Datos de los dashboards | `05_dashboards/datos/` |
| 03.8 | `03_modelo_costos/08_costos_evitados.py` | Agua perdida y cortes: valores de equilibrio (m³ y cliente-hora) | `costos_evitados_*.csv` |
| 03.9 | `03_modelo_costos/09_sensibilidades.py` | Equilibrio sin ρ y con 4,2 %, valor residual, compensación Ley 19.496, escenario combinado, brecha por horizonte y tornado | `sens_*.csv`, `F7_4_tornado.png` |
| 04 | `04_analisis/fase0` … `fase7_costos`, `teleinspeccion` | Tablas y figuras de cada capítulo del informe (`04_analisis/README.md`) | `resultados/analisis/` |

## Dashboards

```bash
streamlit run 05_dashboards/local/app_prediccion.py
streamlit run 05_dashboards/local/app_costos.py      # permite editar los costos de la base y ver el efecto al instante
```

## Documentación

| Documento | Contenido |
|---|---|
| `docs/01_guia_ejecucion.md` | Instalación y ejecución paso a paso en VS Code |
| `docs/02_bd_prediccion.md` | Base de datos de la predicción: cómo se construye el panel y su contrato de datos |
| `docs/03_bd_costos.md` | Base de datos de costos: de dónde sale cada parámetro |
| `docs/04_actualizacion_anual.md` | Qué reemplazar cada año para que la SISS actualice la herramienta |
| `docs/05_supuestos.md` | Supuestos: acordados con la SISS, decisiones propias y de la regulación o literatura |
| `docs/06_registro_decisiones.md` | Cada decisión de modelación de la predicción, con la alternativa descartada y su respaldo |
| `docs/07_modelo_costos.md` | Ecuaciones del modelo de costos, criterios de colapso y resultados |
| `docs/08_revision_literatura.md` | Revisión de literatura: qué respalda cada criterio, valores de referencia y trabajo futuro |
| `docs/09_limitaciones_y_hoja_de_ruta.md` | Qué se corrigió, qué se declara como limitación y hoja de ruta para retomar el trabajo |
| `docs/series_siss.md` | Formato de las series SISS y el error encontrado en la serie de sanciones |
| `docs/formulacion_lcc_jara.md` | La formulación de costos de ciclo de vida de Jara (2025) en la que se basa el modelo de costos |
| `docs/inventario_codigo.md` | Qué hace cada archivo y su origen |

## Datos

Los datos son de la SISS y están en `datos/` (repositorio privado). Las salidas de `resultados/` se regeneran con los
scripts y no se versionan, salvo la base de costos (`db/`) y los datos de los dashboards.
