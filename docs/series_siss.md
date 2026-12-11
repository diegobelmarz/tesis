# Series de datos SISS: qué formato y qué series se usan

## Formato Actual vs Formato Original

Las dos carpetas tienen los mismos 171 archivos y las mismas hojas. La diferencia está en cómo se ordenan las empresas:

- **Formato Original**: una fila por razón social histórica. Una empresa que cambió de nombre queda partida en dos filas
  (por ejemplo, ESSAL hasta 2021 y Suralis desde 2022), y las hojas de variación anual se rompen en el cambio (valor −1).
- **Formato Actual**: una columna clave con la concesionaria vigente consolida su historia en una sola fila.
  Incluye las revisiones más recientes de 2024 y 2025.

Comparación para las 5 empresas, 2014-2025, en las hojas que usa el modelo (`02_base_costos/01_comparar_formatos.py`):

| Serie | Hojas | Valores | Coinciden |
|---|---|---|---|
| 0209 Reposición de redes | las 6 | 360 | 360 |
| 0403 Continuidad AP | clientes por interrupción, cortes no programados, duración | 180 | 180 |
| 0424 Obstrucciones | clientes, duración y número (colectores y uniones) | 90 | 90 |
| 0801 Sanciones | monto total, calidad de servicio, número total | 180 | 165 |
| 0305-0309, 0312 Finanzas | ingresos, costos, resultado, EBITDA, activos, ROA, ROE | 475 | 470 |
| 0301 Producción | facturación AP | 60 | 55 |

Las diferencias (`resultados/costos/diferencias_formatos.csv`) son de dos tipos:

1. **Revisiones de 2024** en finanzas y facturación (Aguas Andinas: ingresos +0,1 %, costos +2,7 %, resultado de
   explotación −3,4 %, EBITDA −2,6 %; facturación de las cinco empresas, entre −0,5 % y +1,2 %; ingresos de Suralis 2021,
   +0,6 %). El Formato Actual tiene la cifra revisada.
2. **Número total de sanciones** (0801, hoja «Total Sanciones»), en Essbio y Suralis. No es una revisión: es un error
   del archivo en Formato Actual. La fila de Essbio trae en 2015-2020, 2022 y 2024 los valores de la fila de Nuevosur
   del Formato Original (por ejemplo, 2015-2020: 10, 9, 6, 12, 11, 5, idénticos a Nuevosur), y Suralis tiene dos cifras
   cortadas (2022: 1 en vez de 31; 2024: 2 en vez de 20). Por eso Essbio aparecía con menos sanciones totales que
   sanciones por calidad, lo que no puede ser. El Formato Original no tiene el problema, y las demás hojas de la serie
   (UTA totales, sanciones por calidad) coinciden en ambos formatos. Essbio se fusionó con ESSEL: en el Formato Original
   ESSEL tiene fila propia en 2020 (2 sanciones) y la sumo a Essbio.

**Decisión**: se usa el Formato Actual (series continuas por concesionaria vigente y cifras revisadas), salvo el número
total de sanciones, que se toma del Formato Original sumando las razones sociales de cada empresa (Essbio + ESSEL,
ESSAL + Suralis). Con esa corrección la multa anual de calidad de servicio de Essbio baja de 2.336 a 2.113 UTA.
La comparación completa la regenera `02_base_costos/01_comparar_formatos.py`.

## Series que usa el modelo

| Serie | Para qué |
|---|---|
| 0209 Reposición de redes | Tasa de reposición observada por empresa y red (promedio 2023-2025) |
| 0801 Sanciones | Multas: UTA de calidad de servicio por año |
| 0403 Continuidad AP, 0424 Obstrucciones | Reparto de las multas entre AP y AS (clientes-hora) y eventos para el costo por evento |
| 0305 Ingresos, 0306 Costos, 0307 Resultados, 0308 EBITDA y utilidad, 0309 Activos, 0310 Patrimonio | Rentabilidad: tendencia + delta |
| 0312 Rentabilidad | ROA y ROE históricos (contraste) |
| 0301 Producción y facturación | Crecimiento del volumen facturado |
| 0103 Clientes, 0113 Longitud de redes, 0204 Inversiones, 0313 Tarifa media, 0406 Continuidad AS, 0802 Ranking, 1101 Cuentas tipo | Contexto y chequeos |
