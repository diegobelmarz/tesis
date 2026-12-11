# Revisión de literatura: qué respalda mis criterios y qué cambié

Releí los trabajos de la carpeta del proyecto y sumé solo las fuentes nuevas que cambian un resultado o responden una
pregunta concreta de la comisión. Son ocho:

- tres sobre la regla de reposición y los costos: Shamir y Howard, Loganathan y Barfuss;
- una que da la cifra chilena independiente: Bruna y Gómez-Lobo;
- una sobre el sesgo de los datos: Scheidegger et al. 2013;
- una sobre costos indirectos: Yerri;
- una sobre el caso inglés: Water UK / Ofwat;
- la tasa social de descuento.

Descarté otras que repetían lo que ya dicen los papers del proyecto.

## 1. Qué cambió en el proyecto

**1.1 La regla de reposición tiene nombre.** Mi modelo repone un metro cuando k · λ ≥ ln(1 + r), con k = c_F / c_R.
Es decir, cuando el costo esperado de sus fallas en un año supera el interés de adelantar la inversión. Es el umbral de
Shamir y Howard (1979), que Walski y Pelliccia (1982) llamaron "tasa crítica de roturas" y Loganathan et al. (2002)
generalizaron a cualquier función de intensidad. La programación dinámica por cohorte que uso aplica esa regla con la λ
proyectada.

**1.2 Valores de referencia para k (comentario de la profesora).** Como k se mide en metros no tiene moneda, así que se
puede tomar de otros países. Lo calculé en `04_analisis/fase7_costos/fase7.py` (T7_6 y F7_3) con tres fuentes:

- **Chile (PR032).** 5,9 a 8,1 m.
- **Barfuss (2023), 802 empresas de EE.UU. y Canadá.** Unos 10.000 USD por rotura y 1 millón USD por milla, o sea k ≈ 16 m.
- **Snider (2021), una empresa canadiense.** 7.000 CAD por reparación y 250 a 400 CAD/m, o sea k ≈ 17,5 a 28 m.

Crucé esos k con tasas de 3 %, 4,2 % (CMA 2026), 6 % (tasa social chilena) y 7 % (DFL 70). En casi todas las
combinaciones, menos del 1 % del largo de la red AP queda sobre el umbral, incluso en 2075 sin reponer. Solo en la
combinación más favorable a reponer (k = 28 m y r = 3 %) se llega a 1,7 %, o 7,6 % con la curva alta. El costo de
equilibrio pide k de 120 a 370 m para la tasa observada. La conclusión de los objetivos 3 y 4 no depende entonces de los
costos chilenos.

El k chileno es más bajo porque reparar una falla cuesta acá 50 UF (rango 25-80 UF según la SISS), mientras que reponer un
metro cuesta del mismo orden que en Norteamérica.

**1.3 Umbral técnico versus umbral económico.** Snider (2021) usa el umbral de AWWA de 0,125 roturas/km/año. Mi red AP
tiene hoy 0,174 fallas/km/año en promedio:

| Año (sin reponer) | Largo de la red AP sobre 0,125 |
|---|---|
| 2025 | 60 % |
| 2050 | 81 % |
| 2075 | 90 % |

Con costos directos, a la empresa le conviene reponer casi nada. Con un estándar de servicio, gran parte de la red ya
debería estar en reposición. La regla del 1,33 % es un estándar de sostenibilidad, no un óptimo de costos directos. Hay
una salvedad: Snider mide la tasa por tubo y yo uso el promedio de la cohorte, así que mis porcentajes son aproximados.

**1.4 Tasas de renovación de referencia.**

| Fuente | Tasa |
|---|---|
| Noruega | 0,68 % |
| Países Bajos | ~1 % |
| Reino Unido | menos de 0,6 % |
| EE.UU. | de 0,5 % en 2015 a 1 % en 2019 |

Las cuatro cifras vienen de Daulat et al. (2024). En Chile, Bruna y Gómez-Lobo (2020) estiman 0,49 % en AP y 0,22 % en
AS, lo que implica vidas de 204 y 454 años. Bruna fue Superintendente de Servicios Sanitarios. Mi tasa observada
(0,40-0,46 % AP) calza con su cifra.

**1.5 Supervivencia selectiva.** Mi panel 2017-2025 solo tiene los tubos que sobrevivieron hasta 2017. Los peores se
repusieron antes. Scheidegger et al. (2013) muestran que ese sesgo subestima la tasa de fallas. Caradot et al. (2018)
observan lo mismo en Berlín: los colectores de más de 100 años parecen mejorar. Hay dos consecuencias para mí:

- Mis pendientes de edad en cohortes viejas son una cota inferior y los resultados son conservadores.
- El piso de crecimiento se justifica también por esto, porque evita extrapolar una pendiente plana que viene del sesgo.

**1.6 El "piso de Canadá" es un piso, no un techo (comentario de la profesora).** El 0,87 % anual viene del hierro dúctil
de la Ciudad A de Snider (2021) sin rehabilitación: 0,15 roturas/km/año en 1985 y 0,2 en 2019. Snider también muestra que
en cinco ciudades canadienses la tasa total se mantuvo o bajó en 45 años, en parte por la rehabilitación. Barfuss (2023)
encuentra una baja cercana a 20 % entre 2018 y 2023 en EE.UU. y Canadá, en parte por el retiro de hierro fundido y asbesto
cemento.

Ese 0,87 % es entonces el crecimiento de un material joven en redes que se renuevan alrededor del 1 %. En Chile, con 0,4 %
de reposición y mucho asbesto cemento de 40 a 60 años, lo esperable es crecer más rápido. Por eso las curvas de 1,4 % y
"alta" son la sensibilidad relevante. A 2100 el multiplicador de fallas AP es:

| Piso | Multiplicador AP a 2100 |
|---|---|
| 0,5 % | 2,3 |
| 0,87 % | 2,5 |
| 1,4 % | 3,3 |
| Curva alta | 5,0 |

El piso mueve el volumen de fallas, pero no la decisión económica: el costo de equilibrio sigue siendo 10 a 60 veces el
actual en todas las curvas.

**1.7 Aprendizaje automático: para ordenar sí, para proyectar no.** Caradot et al. (2018) muestran que el Random Forest
acierta mejor tubo a tubo, pero puede predecir que la condición mejora con la edad. Por eso concluyen que no sirve para
pronósticos de largo plazo. Snider (2021) agrega que el ML que ignora la censura sobreestima fallas tempranas. Es mi
diseño: binomial negativa y Weibull, con edad monótona, para las curvas a 75 años, y RSF y XGBoost como referencia de
discriminación. La binomial negativa además tiene base teórica: es la distribución que genera el proceso de Yule extendido
(LEYP), como muestran Martins et al. (2013).

**1.8 Costos indirectos: no cierran la brecha.** Yerri (2016) encuentra que en roturas de matrices de gran diámetro los
costos indirectos, los que paga la sociedad, superan en promedio a los directos. Si duplico c_F para incluirlos, k pasa de
7 a 14 m, lejos de los 120-370 m de equilibrio. Importan para priorizar matrices críticas, no para la conclusión de red.

**1.9 El problema regulatorio no es solo chileno.** Bruna y Gómez-Lobo (2020) muestran tres cosas:

- La empresa modelo "parte de cero" e incluye costos que la empresa real no incurre.
- El piso de 7 % ha sido la restricción activa.
- Conviene pasar a una base de activos regulada.

En el Reino Unido, Ofwat reconoció que su enfoque creó incentivos de corto plazo y poca atención a la salud de los activos
(Water UK, 2024). En ambos casos la remuneración no está atada a la condición de la red. Eso respalda mi recomendación:
medir la condición de la red (tasa de fallas por cohorte, ITV) y auditar la reposición ejecutada contra la remunerada.

## 2. Cómo uso los trabajos del proyecto

| Trabajo | Qué tomo | Dónde |
|---|---|---|
| Kleiner y Rajani (2001a, b) | La tasa crece con la edad; los modelos físicos piden datos que no existen | Forma de λ(edad); descarte de modelos físicos |
| Scheidegger, Leitão y Scholten (2015) | Todo modelo simplifica la tasa conceptual; validar fuera de muestra | Validación 2025; benchmark |
| Martins, Leitão y Amado (2013) | Con historia corta los modelos se parecen; LEYP sobreestima; LEYP es binomial negativo | Elección de la NB |
| Jenkins, Gokhale y McDonald (2014) | Fechas y materiales supuestos como covariables binarias | Covariable de año dudoso |
| Daulat et al. (2024) | Modelos con varias empresas se transfieren bien; las roturas por causa externa son ruido; tasas de renovación por país | Modelo conjunto; filtro de terceros; 1.4 |
| Winkler et al. (2018); Dawood et al. (2020) | El ML ordena bien, pero es poco interpretable | XGBoost como referencia |
| Snider (2021) | RSF, piso de crecimiento, umbral AWWA, costos de referencia | 1.2, 1.3, 1.6 |
| Caradot et al. (2017, incertidumbre ITV) | Inspección: 20 % de falsos negativos y 15 % de falsos positivos; a nivel de red el error se compensa | ITV agregada, no tubo a tubo |
| Caradot et al. (2017, relevancia); Kley y Caradot (2013) | Modelos de grupo para estrategia; Markov y supervivencia para condición de colectores | Obstrucciones en AS; Markov como trabajo futuro |
| Caradot et al. (2018, Berlín) | El RF no sirve para largo plazo | 1.7 |

## 3. Lo que la literatura sugiere y no hice

1. Corregir la supervivencia selectiva (Scheidegger et al. 2013). Requiere el registro de tubos retirados.
2. Un modelo de condición tipo Markov para AS con la ITV (Kley y Caradot 2013). Requiere ITV de más años y empresas.
3. Valorar los costos indirectos y las interrupciones (Yerri 2016). Cambia la prioridad de matrices críticas.

## Fuentes nuevas

Barfuss, S. L. (2023). *Water Main Break Rates in the USA and Canada: A Comprehensive Study*. Utah State University. https://digitalcommons.usu.edu/water_rep/682

Bruna, R., y Gómez-Lobo, A. (2020). *Regulación del sector sanitario: revisión del sector, desafíos futuros y propuestas de cambios*. CentroCompetencia (CeCo).

Loganathan, G. V., Park, S., y Sherali, H. D. (2002). Threshold break rate for pipeline replacement in water distribution systems. *Journal of Water Resources Planning and Management*, 128(4), 271-279.

Ministerio de Desarrollo Social y Familia. Precios sociales vigentes: tasa social de descuento de 6 %.

Scheidegger, A., Scholten, L., Maurer, M., y Reichert, P. (2013). Extension of pipe failure models to consider the absence of data from replaced pipes. *Water Research*, 47(11), 3696-3705.

Shamir, U., y Howard, C. D. D. (1979). An analytic approach to scheduling pipe replacement. *Journal AWWA*, 71(5), 248-258.

Water UK (2024). *Infrastructure health in the water sector: summary from Water UK*.

Yerri, S. R. (2016). *Empirical Analysis of Large Diameter Water Main Break Consequences* [Tesis de magíster, Clemson University].

Ya estaban en el informe y las uso igual: Walski y Pelliccia (1982); CMA (2026); Damodaran (2026); WA DLGSC (criterio C).
