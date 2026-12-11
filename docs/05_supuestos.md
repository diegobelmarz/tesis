# Supuestos del proyecto: quién los fijó, en qué se apoyan y qué pasa si no se cumplen

Separo los supuestos en tres grupos, porque no tienen el mismo peso ni la misma defensa:

- **A. Acordados con la SISS**: definiciones del regulador o acuerdos con el supervisor (R. Farías). Los acepto como
  marco del estudio; donde no estoy de acuerdo lo digo y muestro la alternativa.
- **B. Decisiones mías**: elecciones de modelación que tomé comparando alternativas con datos.
- **C. De la regulación o la literatura**: valores que tomo de una norma o un trabajo publicado.

La columna "si no se cumple" dice qué cambia en los resultados, y la última, qué haría con más datos o tiempo.

## A. Acordados con la SISS

| Supuesto | Por qué | Si no se cumple | Con más datos o tiempo |
|---|---|---|---|
| El CAPEX de reposición sale del PR032001 (lo ejecutado), no del PR047001 (lo comprometido) | El costo debe ser el real | Si las obras informadas subestiman el costo (p. ej. no incluyen pavimento), reponer sería más caro y la conclusión de no reponer se refuerza | Pedir a las empresas el costo por diámetro y tipo de pavimento |
| Bajo 48 m es reparación (OPEX), desde 48 m es reposición (CAPEX) | Ord. SISS 2354/2020; Res. Ex. 1464/2019 | Ninguno en la predicción; en costos cambia qué obras entran al costo por metro | — |
| Costo por falla AP de 25-30 a 70-80 UF | Juicio experto de la SISS (P. Fuentes) | Es el supuesto más débil del OPEX; por eso el equilibrio se reporta como "cuánto tendría que costar" en vez de depender del valor | Costos de reparación por evento desde los gastos de operación (PR020001) |
| Escenarios: inercial (tasa real 2023-2025), tarifario (1,33 %) y óptimo | Pedido del supervisor (reunión 29-11-2026) | — | — |
| Reponer "por riesgo" (más fallas por km primero) y "por edad" como extremos | Lo que el supervisor describe que hacen las empresas (evitar multas por fallas reiteradas) | Reponer por edad a la misma tasa da 4 % más fallas en 2055 | Regla reactiva simulada con fallas aleatorias |
| Rentabilidad = tendencia + delta | No intento proyectar todo el estado de resultados; solo lo que cambia por las tuberías | El nivel absoluto del ROA depende de la línea base 2025; la diferencia entre escenarios no | Modelo financiero completo con tarifas futuras |
| Multas dentro del OPEX | Pedido del supervisor. La profesora guía pidió excluirlas: en el informe muestro los dos casos | Con multas el OPEX sube ~25 %; no cambia ninguna conclusión | Expedientes de sanción (sistema de Fiscalía) para saber qué fallas generan multas |
| Horizontes de 35, 50 y 75 años | 35 años es el horizonte mínimo del costo total de largo plazo (DFL 70, art. 4); 50 y 75 para ver un posible colapso | A 30-35 años la ola de reposición de 2045 apenas empieza | — |
| La red no crece | Las extensiones son obras de capacidad, no de reposición | Subestima las fallas totales al final del horizonte (0,3-1,3 % de km nuevos por año) | Agregar la tendencia de crecimiento de la red por empresa |
| Fallas como valor esperado continuo | Aceptado por el supervisor | Las cifras son promedios; un año real varía alrededor | Simulación con incertidumbre (bootstrap de la binomial negativa) |

## B. Decisiones mías

| Decisión | Alternativa que descarté | Por qué | Si no se cumple / sensibilidad | Con más datos o tiempo |
|---|---|---|---|---|
| AS se modela como obstrucciones | Solo fallas estructurales (colapsos) | Son el 98 % de los eventos y el indicador de calidad de servicio; los estructurales son muy pocos para estimar | La teleinspección muestra que en los colectores que más se obstruyen el 71 % (Aguas Andinas) tiene nota 4-5: la obstrucción recurrente es en buena parte estructural | Modelo de condición con las notas CCTV (cadenas de Markov; Kley y Caradot, 2013) |
| Binomial negativa por cohorte con la edad, para el modelo de costos | Weibull, Random Survival Forest, XGBoost | Es el único que predice número de fallas con una curva por edad válida (8 de 9 materiales); los árboles no extrapolan la edad (0 de 9) | El XGBoost táctico ordena levemente mejor el año siguiente, pero su ventaja venía de memorizar la ubicación | — |
| Weibull para priorizar tramos al año siguiente | XGBoost con coordenadas | Igual captura sin coordenadas, interpretable y mejor calibrado | — | — |
| Piso de crecimiento de 0,87 % anual fuera de lo observado | Extrapolar la exponencial; quedarse plano | Una curva plana deja al modelo sin costo de esperar; 0,87 % viene de Snider (2021) por analogía | Es el supuesto que más pesa a largo plazo: con 0,5 % o 1,4 % el multiplicador de fallas a 30 años va de 1,64 a 1,74 (AP). Ver T7_5 | Registros de fallas anteriores a 2017 y catastros con los tubos retirados |
| Acotar λ con la forma Weibull desde la edad máxima observada | Exponencial sin tope (queda como curva "alta") | El Weibull da la desaceleración que la literatura describe | La curva alta es la sensibilidad | — |
| AS entrenado con 2021-2024 | 2017-2024 | Desde 2021 la obstrucción se asigna por código de tramo, no por cercanía | — | — |
| Tubos con año dudoso: dentro del ajuste con efecto propio; edad imputada por mediana del grupo para proyectar | Excluirlos; edad nominal | Mejora captura y calibración sin cambiar las pendientes | Edad nominal como sensibilidad | Año de instalación validado por la empresa |
| Nivel de cada empresa fijo en el último año de entrenamiento | Proyectar la tendencia 2017-2024 | Parte del alza es de registro, no de deterioro | Si el alza es real, las fallas futuras están subestimadas | — |
| Costo mínimo por programación dinámica por cohorte | LP de Jara con solver | Sin restricciones que acoplen cohortes son equivalentes; la PD es exacta y rápida | — | LP con restricciones de presupuesto o suavizamiento del CAPEX |
| Lo repuesto pasa a HDPE (AP) o PVC (AS) | Reponer con el mismo material | El asbesto cemento está prohibido y es lo que instalan hoy | — | — |
| Tasa de descuento 7 % real | Tasa social (6 %) | Es la tasa del regulador para la empresa modelo | Con tasa menor, reponer antes es algo más atractivo (sensibilidad en el dashboard) | — |
| Multa esperada = sanciones de calidad repartidas por clientes-hora | Multar cada falla | Las sanciones son por expediente, no por falla | Es un promedio: subestima el riesgo en sectores con fallas reiteradas | Expedientes con el tipo de falla que los originó |
| Colapso AS = 0,5 % de los eventos | — | PR013 2021-2024 (código 2 / obstrucciones) | Aun si el 100 % de los eventos AS fueran colapsos (100 UF), el costo por evento seguiría bajo el de equilibrio (220-630 UF) | Separar obstrucciones y roturas en el modelo |
| Criterios de colapso A, B y C | Un umbral único de ROA | No hay un umbral único en la literatura; uso uno por familia (económica, financiera, de gestión de activos) | — | Criterio legal (caducidad) con historial de expedientes |
| Total de sanciones del Formato Original | Formato Actual | El Formato Actual tiene un desfase de filas en Essbio | Con el Actual, la multa de calidad de Essbio sube 10,6 % (2.336 vs 2.113 UTA al año) | — |

## C. De la regulación o la literatura

| Valor | Fuente |
|---|---|
| Vida útil de redes de 75 años (1,33 % anual) | Modelo tarifario de empresa eficiente (estudios tarifarios SISS) |
| Tasa de costo de capital mínima 7 % | DFL MOP 70/1988, art. 5 |
| Horizonte mínimo del costo total de largo plazo: 35 años | DFL MOP 70/1988, art. 4 |
| Crecimiento exponencial de las roturas con la edad | Shamir y Howard (1979); Kleiner y Rajani (2001) |
| Momento óptimo de reponer = cruce de valor presente; regla k·λ ≥ ln(1+r) | Shamir y Howard (1979); Walski y Pelliccia (1982); Loganathan et al. (2002) |
| k de referencia sin costos chilenos: 16 m y 17,5-28 m | Barfuss (2023), ~10.000 USD por rotura y 1 millón USD por milla; Snider (2021), 7.000 CAD por reparación y 250-400 CAD/m (T7_6) |
| Umbral técnico de condición: 0,125 roturas/km/año | AWWA (2001), citado por Snider (2021) |
| Tasa social de descuento 6 % (sensibilidad) | Ministerio de Desarrollo Social y Familia, precios sociales |
| Binomial negativa = distribución que genera el proceso LEYP | Martins, Leitão y Amado (2013) |
| Años y materiales supuestos como covariable | Jenkins, Gokhale y McDonald (2014) |
| Curvas de largo plazo con modelos estadísticos monótonos, no con ML | Caradot et al. (2018); Snider (2021) |
| Inversión observada en redes Chile 0,49 % AP y 0,22 % AS | Bruna y Gómez-Lobo (2020) |
| Piso de 0,87 % anual | Snider (2021), hierro dúctil sin rehabilitación (Ciudad A). Es un piso: viene de una red que se renueva cerca de 1 % y de un material joven (ver docs/08_revision_literatura.md, 1.6) |
| Costo de capital del agua regulada en el Reino Unido: 3,97-4,20 % real | Ofwat PR24 y CMA (2026) |
| Costo de capital de empresas de agua en EE.UU.: 4,93 % | Damodaran (enero 2026) |
| Reposición bajo 90 % de lo exigido por la vida útil = no sostenible | Asset Sustainability Ratio, gobiernos locales de Australia |

El respaldo bibliográfico de cada criterio, y lo que la literatura sugiere y no hice, está en
`docs/08_revision_literatura.md`.
