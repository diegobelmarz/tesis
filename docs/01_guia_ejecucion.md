# Guía de ejecución en VS Code

## 1. Una sola vez: instalar

1. **Python 3.11 o superior** y **R 4.3 o superior** (R solo hace falta para el paso 01, la predicción).
2. Abrir la carpeta del repositorio en VS Code (`Archivo > Abrir carpeta`). VS Code ofrece instalar las extensiones
   recomendadas (Python, Jupyter, R): aceptar.
3. En la terminal de VS Code (`Terminal > Nueva terminal`), desde la raíz del repositorio:

```bash
python3 -m venv .venv
source .venv/bin/activate            # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
Rscript instalar_paquetes.R          # solo para el paso 01
```

4. Elegir el intérprete `.venv` en VS Code (abajo a la derecha, o `Ctrl/Cmd + Shift + P` > *Python: Select Interpreter*).

**Siempre se corre desde la raíz del repositorio** (la carpeta que tiene `config.py`). Los scripts calculan sus rutas
desde ahí, así que funcionan igual con el botón ▷ de VS Code o desde la terminal.

## 2. Correr todo de una vez

```bash
bash correr_todo.sh                    # bases y modelo de costos + análisis de costos (~10 min)
bash correr_todo.sh --con-prediccion   # además la predicción en R desde el panel (~20 min más, ~6 GB de RAM)
```

Sin `--con-prediccion`, el modelo de costos usa los insumos de la última corrida de la predicción, guardados en
`datos/respaldo_prediccion/`. Son idénticos a los que produce la cadena en R (se verificó archivo por archivo).

## 3. Correr paso a paso (recomendado para revisar)

Cada script de Python está dividido en celdas `# %%`: con el archivo abierto, *Run Cell* (o `Shift + Enter`) corre una
celda en la ventana interactiva y deja las tablas en memoria para mirarlas. El orden es el de la tabla del README.

### Paso 01 — Predicción de fallas (R)

```bash
python 01_prediccion_fallas/01_preparar_panel.py          # revisa el contrato de datos del panel
bash 01_prediccion_fallas/correr_prediccion.sh            # 01.2 a 01.4 para AP y AS
```

Para correr una sola red o mirar el modelo por dentro, abrir `01_prediccion_fallas/02_binomial_negativa.Rmd`: cada
bloque de código se puede correr en la consola de R de VS Code. El informe HTML queda en
`resultados/prediccion/modelo_nb_{AP,AS}.html` (coeficientes, validación 2025, curvas λ por edad).

| Qué revisar | Dónde |
|---|---|
| Validación 2025 (observado / predicho, captura del 10 %) | `resultados/prediccion/nb/{AP,AS}/metricas_validacion.csv` |
| Pendientes de edad por material | `resultados/prediccion/nb/{AP,AS}/pendientes_por_material.csv` |
| Forma Weibull por material | `resultados/prediccion/supervivencia/{AP,AS}/weibull_forma.csv` |
| Insumos del modelo de costos | `resultados/prediccion/insumos_lcc/{AP,AS}/` |

### Paso 02 — Base de costos (Python)

```bash
python 02_base_costos/01_comparar_formatos.py
python 02_base_costos/02_obras_pr032.py
python 02_base_costos/03_series_siss.py
python 02_base_costos/04_construir_bd.py
python 03_modelo_costos/00_observado.py      # la base completa usa el largo de tramos y θ que calcula este paso
python 02_base_costos/05_bbdd_completa.py
```

Al final, `db/bbdd_costos_v1.xlsx` se puede abrir en Excel: la hoja `0_LEEME` explica las capas y `0_diccionario`
cada columna.

### Paso 03 — Modelo de costos (Python)

```bash
python 03_modelo_costos/01_escenarios.py     # ~3 min
python 03_modelo_costos/02_costos.py         # ~5 min
python 03_modelo_costos/03_equilibrio.py
python 03_modelo_costos/04_rentabilidad.py
python 03_modelo_costos/05_colapso.py
python 03_modelo_costos/06_proyeccion_externa.py
python 03_modelo_costos/07_exportar_dashboards.py
python 03_modelo_costos/08_costos_evitados.py
python 03_modelo_costos/09_sensibilidades.py
```

### Paso 04 — Tablas y figuras del informe

`04_analisis/README.md` dice qué script produce cada tabla y figura, en qué capítulo va y qué necesita.

### Paso 05 — Dashboards

```bash
streamlit run 05_dashboards/local/app_prediccion.py
streamlit run 05_dashboards/local/app_costos.py
```

## 4. Si algo falla

- `ModuleNotFoundError: config`: se está corriendo desde otra carpeta. Abrir la raíz del repositorio en VS Code.
- `Falta datos/prediccion/panel_...`: el panel no está o la ventana de `config.py` no calza con el nombre del archivo.
- El Rmd se cae por memoria en AP: cerrar otros programas; necesita ~6 GB libres.
- Cada paso de `correr_todo.sh` deja su log en `resultados/logs/`.
