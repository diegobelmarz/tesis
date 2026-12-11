# Base de datos del modelo de costos: de dónde sale cada dato

La base de costos se arma con `02_base_costos/` a partir de tres fuentes que la SISS ya recibe de las empresas, más
cuatro supuestos que no tienen una fuente regulatoria y que por eso se tratan como rangos.

| Archivo (en `datos/costos/`) | Qué es | Lo usa |
|---|---|---|
| `PR032001_2017-2025.xlsx` | Autocontrol de los Planes de Desarrollo: obras ejecutadas, con monto y longitud | Costo de reposición por metro (CAPEX) |
| `series_siss/` | Series de datos SISS, "Formato Actual" (171 Excel) | Tasas de reposición, sanciones, eventos, finanzas |
| `series_siss_original/` | 19 de esas series en "Formato Original" | Comparación de formatos (02.1) y n.º total de sanciones |

Salidas: `db/costos.sqlite` (la lee el modelo), `db/costos.xlsx` (copia legible) y `db/bbdd_costos_v1.xlsx` /
`.sqlite` (base completa en tres capas con diccionario de columnas, la que se entrega).

## Parámetros y su origen

| Parámetro | Valor (2025) | Fuente | Cómo se calcula |
|---|---|---|---|
| Costo de reposición AP | 6,2-8,5 UF/m según empresa | PR032001 | Obras de reposición (Tipo de Inversión 2) de redes (obra tipo 803; 802 en Essbio) terminadas, ≥ 48 m, 1-100 UF/m; suma de montos / suma de metros |
| Costo de reposición AS | 6,5-13,7 UF/m | PR032001 | Igual, obra tipo 903 |
| Costo por falla AP | 27,5 / 50 / 75 UF | SISS (P. Fuentes, 02-04-2026) | Abrazadera (25-30 UF) a cambio de 6-12 m de tubo (70-80 UF). Coherente con el costo por metro: 6-12 m × 7 UF/m |
| Costo por obstrucción AS | 2,6 / 5 / 10 UF (limpieza) | Esval 2017 (bajo); SISS (P. Fuentes, 27-11-2026) | Limpieza = fracción de una reparación. Pendiente: reemplazar con el PR020001 (gastos de operación) cuando la SISS lo extraiga |
| Costo por colapso de colector AS | 75 / 100 / 150 UF | SISS (P. Fuentes, 27-11-2026) | 1,5 a 2 veces una reparación AP equivalente |
| Fracción de colapsos AS | 0,5 % de los eventos | PR013 2021-2024 | 852 eventos estructurales (código 2) / ~163.500 obstrucciones. La teleinspección sugiere que es un piso (`04_analisis/teleinspeccion`) |
| Multa esperada por evento | AP 0,9-38 UF; AS 0,04-3,2 UF | Series 0801, 0403, 0424 | UTA de sanciones por calidad de servicio × 21 UF/UTA, repartidas entre AP y AS por clientes-hora afectados y divididas por los eventos de cada red |
| Tasa de reposición observada | AP 0,19-0,57 %; AS 0,26-0,58 % | Serie 0209 | Promedio de los tres últimos años, por empresa y red |
| Línea base financiera | ingresos, resultado, EBITDA, activos, patrimonio | Series 0305-0310 | Año base, en MM UF |
| ROA antes y después de impuestos | 3,2-7,3 % y 2,2-6,3 % | Serie 0312 | Año base |
| Crecimiento del volumen | por empresa | Serie 0301 | Tasa anual de la facturación AP en 10 años |
| Tasa de descuento | 7 % real | DFL MOP 70/1988, art. 5 | Piso de la tasa de costo de capital |
| Horizontes | 35, 50 y 75 años | DFL 70, art. 4 (35 años); supervisor | Ver `docs/05_supuestos.md` |
| Umbrales de colapso | 7 %, 4,2 %, 0 %, 90 % | DFL 70; CMA/Ofwat PR24; Damodaran; estándar australiano | Ver `docs/07_modelo_costos.md` |

## Series SISS: cuáles uso y por qué el Formato Actual

Uso 19 de las 171 series (catálogo con el uso de cada una en la hoja `F2_catalogo_series` de la base completa). Elegí
el **Formato Actual** porque consolida la historia de cada concesionaria vigente en una fila y trae las cifras
revisadas de 2024-2025. Comparé ambos formatos valor por valor (`02_base_costos/01_comparar_formatos.py`): coinciden,
salvo revisiones menores y un error en la hoja "Total Sanciones" de la serie 0801 del Formato Actual (detalle en
`docs/series_siss.md`). Por eso el número total de sanciones lo tomo del Formato Original.

## Qué hacer cada año

1. Reemplazar `PR032001_<ventana>.xlsx` por el nuevo (mismo formato de columnas del protocolo).
2. Reemplazar las series de `series_siss/` (y `series_siss_original/0801*.xlsx`) por las publicadas.
3. Si hay un dato mejor para el costo por evento (p. ej. el PR020001), editarlo en `02_base_costos/04_construir_bd.py`
   (bloque "Costo por evento") o directamente en el dashboard local; queda registrado en la base.
4. Correr `02_base_costos/` y `03_modelo_costos/` en orden (README).
