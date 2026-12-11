# Revisión de literatura: qué respalda mis criterios y qué cambié

Releí los 13 trabajos de la carpeta del proyecto y busqué trabajos nuevos en cinco temas:

1. Modelos de fallas y sesgos de los datos.
2. Estadística versus aprendizaje automático para proyectar a largo plazo.
3. Alcantarillado e inspección por cámara (ITV).
4. Momento económico de reponer y costos de una falla.
5. Regulación e incentivos a invertir.

Para cada trabajo anoto qué afirma, qué criterio mío toca y si lo respalda, lo matiza o me obliga a cambiar algo. La
sección 1 resume lo que cambió en el proyecto. Las secciones 2 a 5 son el detalle por tema. La sección 6 lista lo que la
literatura sugiere y no hice. La sección 7 junta las preguntas de la comisión que esta revisión ayuda a responder.

## 1. Qué cambió en el proyecto por esta revisión

**1.1 La regla de reposición tiene nombre y antecedentes.** Mi modelo repone un metro cuando
k · λ ≥ ln(1 + r), con k = c_F / c_R. Es decir, cuando el costo esperado de sus fallas en un año supera el interés de
adelantar la inversión. Es el umbral de Shamir y Howard (1979). Walski y Pelliccia (1982) lo llamaron "tasa crítica de
roturas" y Loganathan et al. (2002) lo generalizaron como *threshold break rate* para cualquier función de intensidad. Ya
no es "mi regla", es la regla clásica de la disciplina. La programación dinámica por cohorte que uso la aplica con la λ
proyectada, sin la aproximación exponencial.

**1.2 Valores de referencia para k (comentario de la profesora).** Como k se mide en metros no tiene moneda, así que se
puede tomar de otros países. Lo calculé en `04_analisis/fase7_costos/fase7.py` (tabla T7_6 y figura F7_3). Hay tres
fuentes:

- **Chile (PR032).** 5,9 a 8,1 m.
- **Barfuss (2023), 802 empresas de EE.UU. y Canadá.** Unos 10.000 USD por rotura y 1 millón USD por milla, o sea k ≈ 16 m.
- **Snider (2021), una empresa canadiense.** 7.000 CAD por reparación y 250 a 400 CAD/m, o sea k ≈ 17,5 a 28 m.

Crucé esos k con cuatro tasas: 3 % (Snider), 4,2 % (CMA 2026), 6 % (tasa social chilena) y 7 % (DFL 70). En casi todas las
combinaciones, menos del 1 % del largo de la red AP queda sobre el umbral económico, incluso en 2075 sin reponer nada. La
excepción es la más favorable a reponer (k = 28 m y r = 3 %): ahí la red sobre el umbral llega a 1,7 % en 2075, o 7,6 %
con la curva alta. El costo de equilibrio que calculé antes pide k de 120 a 450 m para la tasa observada. La conclusión
de los objetivos 3 y 4 no depende entonces de los costos chilenos, que eran el punto débil.

Por qué el k chileno es más bajo:

- El costo por metro de reponer es del mismo orden que en Norteamérica.
- El costo por falla chileno (50 UF, rango 25-80 UF según la SISS) es varias veces menor que los 10.000 USD de Barfuss.
- Con un k bajo, reponer conviene todavía menos.

**1.3 Umbral técnico versus umbral económico.** AWWA (2001), citado por Snider (2021), propone 0,125 roturas/km/año
como umbral de condición de la red. Mi red AP tiene hoy 0,174 fallas/km/año en promedio:

| Año (sin reponer) | Largo de la red AP sobre 0,125 |
|---|---|
| 2025 | 60 % |
| 2050 | 81 % |
| 2075 | 90 % |

Ese es el centro del problema regulatorio. Con costos directos, a la empresa le conviene reponer casi nada. Con un
estándar de servicio, gran parte de la red ya debería estar en reposición. La regla tarifaria del 1,33 % no es un óptimo
de costos directos: es un estándar de sostenibilidad. Hay una salvedad: en Snider la tasa es por tubo observado y en mi
caso es el promedio de la cohorte, así que mis porcentajes son aproximados.

**1.4 Tasas de renovación de referencia.**

| Fuente | Tasa |
|---|---|
| Noruega | 0,68 % |
| Países Bajos | ~1 % |
| Reino Unido | menos de 0,6 % |
| EE.UU. | de 0,5 % en 2015 a 1 % en 2019 |
| Tasa que se considera adecuada para la OCDE | 2 % |
| Rango recomendado por Folkman (2018) | 1 a 1,6 % (ciclos de 60 a 100 años) |

Las cinco primeras filas vienen de Daulat et al. (2024).

En Chile, Bruna y Gómez-Lobo (2020) estiman 0,49 % en AP y 0,22 % en AS. Eso implica vidas de 204 y 454 años. Bruna fue
Superintendente de Servicios Sanitarios entre 2016 y 2019. Mi tasa observada (0,40-0,46 % AP) es consistente con su cifra
y con la de EE.UU. antes de 2015.

**1.5 Supervivencia selectiva: por qué los tubos viejos parecen "mejores".** Mi panel 2017-2025 solo tiene los tubos que
sobrevivieron hasta 2017. Los peores se repusieron antes y no están. Scheidegger et al. (2013) muestran que ese sesgo
subestima la tasa de fallas, y que al corregirlo el modelo predice más fallas. Le Gat lo incorporó al LEYP como
"LEYP2s" (2016). Dos observaciones apuntan al mismo efecto:

- Laven (2024), con más de 10 millones de tubo-año de cuatro países, encuentra que la tasa de fallas alcanza un máximo
  cerca de los 40 años y luego baja durante décadas.
- Caradot et al. (2018a) ven que los colectores de más de 100 años parecen mejorar levemente.

Para mí tiene dos consecuencias:

- Mis pendientes de edad en cohortes viejas probablemente están sesgadas hacia abajo, así que los resultados son
  conservadores: hay más fallas futuras, no menos.
- El piso de crecimiento se justifica también por esto. Sin él, la extrapolación heredaría una pendiente plana que viene
  del sesgo y no de la física del tubo.

**1.6 El "piso de Canadá" y por qué es un piso y no un techo (comentario de la profesora).** El 0,87 % anual viene de la
tasa de fallas del hierro dúctil de la Ciudad A de Snider (2021) en el escenario sin rehabilitación: 0,15 roturas/km/año
en 1985, 0,175 en 2015 y 0,2 en 2019. Tres hechos lo ponen en contexto:

- En las cinco ciudades canadienses que estudia Snider, la tasa total se mantuvo estable o bajó en 45 años. Él lo
  atribuye en parte a la rehabilitación: protección catódica, revestimiento y cambio a PVC.
- Barfuss (2023) encuentra que la tasa de EE.UU. y Canadá bajó cerca de 20 % entre 2018 y 2023. Lo atribuye en parte al
  retiro de hierro fundido y asbesto cemento.
- El piso es el crecimiento de un material relativamente joven (dúctil), sin rehabilitación, en una red que sí se renueva
  alrededor del 1 %.

En Chile, con 0,4 % de reposición y una red dominada por asbesto cemento de 40 a 60 años, lo esperable es crecer más
rápido. Por eso el 0,87 % es el supuesto prudente, y las curvas 1,4 % y "alta" son la sensibilidad hacia arriba. A 2100 el
multiplicador de fallas AP es 2,3 con piso 0,5 %, 2,5 con 0,87 %, 3,3 con 1,4 % y 5,0 con la curva alta (T7_5).
El piso mueve el volumen de fallas, pero no cambia la decisión económica: el costo de equilibrio sigue siendo 10 a 60
veces el actual en todas las curvas.

**1.7 La binomial negativa tiene base teórica, no solo estadística.** La NB surge como mezcla gamma de procesos de
Poisson: cada tubo tiene su propia tasa y la gamma describe esa heterogeneidad no observada. Le Gat (2014, 2016) muestra
además que el proceso de Yule extendido (LEYP) produce conteos binomiales negativos. Mi θ (0,079 en AP y 0,140 en AS) es
entonces la medida de cuánto difieren tubos que el catastro describe igual. No es un parche para la sobredispersión.

**1.8 Aprendizaje automático: para ordenar sí, para proyectar no.** Caradot et al. (2018a) comparan Random Forest y
GompitZ con 115.258 inspecciones de Berlín. El Random Forest acierta mejor tubo a tubo, pero puede predecir que la
condición mejora con la edad. Los autores concluyen que no debe usarse para pronósticos de largo plazo, mientras que el
modelo estadístico, que no puede "rejuvenecer", sí sirve para planificar presupuestos. Snider (2021) llega a algo
parecido desde otro lado: los modelos de ML que ignoran la censura sobreestiman fallas tempranas. Es exactamente mi
diseño:

- Binomial negativa y Weibull, con edad monótona, para las curvas de 30 a 75 años.
- RSF y XGBoost como referencia de discriminación.
- Modelo táctico con historial para priorizar.

Kley y Caradot (2013) y Ana y Bauwens (2010) lo formulan como modelos de grupo (estratégicos) versus modelos de tubo
(operativos). Mi modelo de costos usa los de grupo.

**1.9 Costos indirectos: no cierran la brecha.** Yerri (2016) revisó 20 roturas de matrices de gran diámetro en EE.UU. y
encontró que en promedio los costos indirectos, los que paga la sociedad, superan a los directos. LaRiviere et al. (2016)
midieron con un diseño causal el efecto de las roturas sobre la congestión en Washington D.C. Encontraron un efecto
pequeño y concluyen que el tráfico, por sí solo, no justifica cambiar la estrategia de reparación. Si duplico c_F para
incluir costos indirectos, k pasa de 7 a 14 m, lejos de los 120-450 m de equilibrio. Los costos indirectos importan para
priorizar matrices críticas, no para la conclusión a nivel de red.

**1.10 El problema regulatorio no es solo chileno.**

- Bruna y Gómez-Lobo (2020) muestran que la empresa modelo "parte de cero" e incluye costos que la empresa real nunca
  incurrió ni incurrirá, como la rotura y reposición de pavimentos. También muestran que el piso de 7 % ha sido la
  restricción activa en las últimas fijaciones, con un costo de capital efectivo que estiman en 5 a 6 %. Proponen pasar a
  un esquema de base de activos regulada (RAB) con price cap.
- En el Reino Unido, Ofwat reconoció que su enfoque creó incentivos de corto plazo y poca atención a la salud de los
  activos en 2015-2020. La comisión independiente del agua concluyó que las fijaciones desde 2009 llevaron a
  subinversión.
- En los dos casos la falla es la misma: la remuneración no está atada a la condición de la red.

Eso respalda mi recomendación principal: auditar la reposición ejecutada contra la remunerada y medir la condición de la
red (tasa de fallas por cohorte, ITV), no solo los kilómetros repuestos.

## 2. Modelo de fallas

| Trabajo | Qué afirma | Criterio mío que toca | Efecto |
|---|---|---|---|
| Kleiner y Rajani (2001), revisión estadística | Catálogo de modelos de roturas: exponenciales en el tiempo, Poisson, supervivencia; el crecimiento con la edad es la regularidad más robusta | Forma exponencial de λ(edad) | Respalda |
| Rajani y Kleiner (2001), revisión física | Los modelos físicos (corrosión, cargas) necesitan datos de suelo y espesor que rara vez existen | Descartar modelos físicos | Respalda |
| Scheidegger, Leitão y Scholten (2015) | Todos los modelos simplifican la tasa de falla conceptual (dependencia de la edad y de las fallas previas); la selección de covariables debe validarse por validación cruzada | Validación temporal 2025; comparar NB, Weibull, RSF | Respalda |
| Martins, Leitão y Amado (2013) | Con historia corta, Poisson, Weibull (WALM) y LEYP predicen parecido; WALM es el mejor; LEYP sobreestima en validación temporal | No usar LEYP como modelo principal | Respalda |
| Le Gat (2014, 2016) | LEYP: la intensidad crece con la edad y con las fallas previas; su distribución es binomial negativa | Base teórica de la NB y de θ | Respalda (1.7) |
| Scheidegger et al. (2013) | Sin los tubos repuestos, el modelo subestima la tasa de falla (sesgo de supervivencia selectiva) | Interpretación de pendientes bajas en tubos viejos | Matiza: resultados conservadores (1.5) |
| Carrión et al. (2010) | Datos de roturas con truncamiento por la izquierda y censura por la derecha requieren estimadores que condicionen en la entrada tardía | Weibull con entrada a su edad en 2017 y censura por intervalo | Respalda |
| Jenkins, Gokhale y McDonald (2014) | Fechas y materiales supuestos entran como covariables binarias (AssumedDate, AssumedMaterial) para que su sesgo no contamine la curva | Covariable de año dudoso en la NB | Respalda directamente |
| Kleiner y Rajani (2010), citado en Scheidegger (2015) | Covariables que cambian en el tiempo (clima, estación) mejoran la predicción anual | Efecto empresa × año | Respalda; la mejora pendiente es usar clima explícito |
| Daulat et al. (2024) | Modelos entrenados con varias empresas predicen empresas no incluidas casi tan bien como los locales; las roturas por causa externa son ruido (1 de cada 6 en la base holandesa); tubos con y sin fallas previas se comportan muy distinto | Modelo conjunto con efecto empresa; filtro de terceros y fuerza mayor; tubos virtuales en Weibull | Respalda; abre la puerta a aplicar el modelo a otras concesionarias |
| Winkler et al. (2018) | Árboles potenciados discriminan bien tubos con riesgo; la reconstrucción de datos faltantes mejora el ajuste | XGBoost como referencia | Respalda |
| Dawood et al. (2020) | Revisión de IA para deterioro: buena capacidad predictiva, poca interpretabilidad y dependencia de datos | Usar ML como referencia, no como base del LCC | Respalda |
| Snider (2021) | RSF supera a Weibull y XGBoost en tiempo a la siguiente falla; incorporar la censura evita sesgo de fallas tempranas | RSF en el benchmark | Respalda |
| Laven (2024) | Con más de 10 millones de tubo-año: largo, edad, diámetro, material e historial son significativos; la tasa cae con el diámetro y tiene un máximo cerca de los 40 años | Diámetro en la cohorte; interpretación del máximo como supervivencia selectiva | Respalda y matiza |
| Barfuss (2023); Folkman (2018) | Tasas por material: PVC la menor; hierro fundido y asbesto cemento las mayores; edad media de falla 53 años | Orden de materiales en mis curvas | Respalda |

## 3. Costos y momento de reponer

| Trabajo | Qué afirma | Criterio mío que toca | Efecto |
|---|---|---|---|
| Shamir y Howard (1979) | Momento óptimo: cuando la tasa de roturas alcanza ln(1+r)·C/B | Regla k·λ ≥ ln(1+r) | Respalda (1.1) |
| Walski y Pelliccia (1982) | Tasa crítica de roturas que separa reparar de reponer | Ídem | Respalda |
| Loganathan, Park y Sherali (2002) | Umbral general para cualquier intensidad (ROCOF o riesgo) | Aplicar la regla con λ de la NB | Respalda |
| Mailhot, Poulin y Villeneuve (2003) | Tiempo óptimo de reposición con distribuciones de todas las fallas sucesivas | Uso de valores esperados | Matiza: mi decisión usa medias |
| Kleiner, Adams y Rogers (1998) | Planificación de largo plazo con costo presente de una serie infinita de costos y capacidad hidráulica | Horizonte interno de 150 años para evitar el efecto de fin de horizonte | Respalda |
| Nafi y Kleiner (2010) | Programar la reposición junto con obras vecinas (pavimento) baja el costo por economías de escala | Interpretación de "aprovechar la pavimentación de terceros" | Matiza: coordinar con obras viales es buena práctica; el problema es la tasa total, no la coordinación |
| Herz (1996); CARE-W/KANEW | Modelo de supervivencia por cohortes para estrategias de largo plazo | Escenarios por cohorte | Respalda: mi enfoque es de esta familia |
| Snider (2021), capítulo 5 | Costo anual equivalente; 7.000 CAD por reparación, 230-615 CAD/m, r = 3 % | k de referencia (1.2) | Agrega |
| Barfuss (2023) | 260.000 roturas al año, 2.600 millones USD en reparaciones (~10.000 USD por rotura); 1 millón USD por milla | k de referencia | Agrega |
| Yerri (2016) | En roturas de gran diámetro los costos indirectos superan a los directos | Costos excluidos del OPEX | Matiza (1.9) |
| LaRiviere, Wichman y Cunningham (2016) | La congestión por roturas es estadísticamente significativa pero económicamente pequeña | Ídem | Respalda excluirla |
| Engelhardt et al. (2002) | Costo de ciclo de vida para definir el gasto de mantención de largo plazo | Enfoque LCC | Respalda |

## 4. Regulación e incentivos

| Trabajo | Qué afirma | Criterio mío que toca | Efecto |
|---|---|---|---|
| Gómez-Lobo y Vargas (2001) | La empresa modelo "no es realmente un mecanismo de incentivos" | Problema central de la memoria | Respalda |
| Bruna y Gómez-Lobo (2020) | Inversión en redes AP 0,49 % y AS 0,22 % al año; la empresa modelo incluye costos que nunca se incurren; el piso de 7 % es la restricción activa; costo de capital real 5-6 %; propuesta de RAB | Tasa observada; brecha remunerada versus ejecutada; tasa de descuento | Respalda y da cifra chilena independiente |
| Ofwat (2022), vía Water UK (2024) | El enfoque regulatorio creó incentivos de corto plazo; faltó atención a la salud de los activos | Lectura del incentivo cortoplacista | Respalda con un caso de otro país |
| CMA (2026); Ofwat PR24 | Costo de capital real del agua 4,20 % y 3,97 % | Umbral B2 | Ya incluido |
| Damodaran (enero 2026) | Costo de capital de empresas de agua en EE.UU.: 4,93 % | Sensibilidad B2 | Ya incluido |
| Ministerio de Desarrollo Social y Familia, precios sociales | Tasa social de descuento 6 % | Sensibilidad de r | Agrega (T7_6) |
| WA DLGSC | Asset Sustainability Ratio ≥ 90 % | Criterio C | Ya incluido |

## 5. Alcantarillado e inspección

| Trabajo | Qué afirma | Criterio mío que toca | Efecto |
|---|---|---|---|
| Caradot et al. (2017), incertidumbre de la ITV | Con inspecciones dobles: 80 % de acierto en tubos en mal estado, 20 % de falsos negativos y 15 % de falsos positivos; a nivel de red el error se compensa | Usar la ITV agregada por cohorte y no como verdad tubo a tubo | Respalda |
| Caradot et al. (2017), relevancia de los modelos (UWJ) | Con unos 1.000 tubos inspeccionados, GompitZ simula bien la condición futura de la red; un modelo simple no | Contraste ITV como validación agregada | Respalda |
| Caradot et al. (2018a) | Random Forest mejor tubo a tubo pero no apto para largo plazo | ML no para proyectar | Respalda (1.8) |
| Kley y Caradot (2013); Ana y Bauwens (2010) | Modelos de grupo para estrategia y de tubo para operación; Markov y supervivencia son el estándar para condición de colectores | Obstrucciones como evento en AS; condición vía ITV | Respalda; Markov queda como trabajo futuro |
| Egger et al. (2013) | Se pueden calibrar modelos de deterioro sin historial si se corrige el sesgo por ausencia de los tubos ya rehabilitados | ITV de un solo corte | Agrega |
| Tscheikner-Gratl et al. (2019) | La gestión de colectores necesita integrar condición, costos y otras infraestructuras urbanas | Alcance AS | Respalda |

## 6. Lo que la literatura sugiere y no hice (ordenado por impacto esperado)

1. **Corregir la supervivencia selectiva** (Scheidegger et al. 2013; LEYP2s). Requiere el registro de los tubos
   retirados. Es lo que más podría mover las curvas de cohortes viejas, y hacia arriba.
2. **Modelo de condición tipo Markov o GompitZ para AS con la ITV** (Kley y Caradot 2013; Caradot et al. 2017). Requiere
   ITV de más años y de las cinco empresas. Hoy solo respondieron Essbio y Aguas Andinas este año.
3. **Costos indirectos y valor de las interrupciones** (Yerri 2016; enfoque de Ofwat con disposición a pagar). Cambiaría
   la priorización de matrices críticas, no la conclusión de red (1.9).
4. **Covariables dinámicas** (clima, presión; Kleiner y Rajani 2010). Reemplazaría parte del efecto empresa × año.
5. **Programación con presupuesto y obras viales** (Nafi y Kleiner 2010). Es el paso de la estrategia al plan
   quinquenal.
6. **Historial de fallas por tubo para priorizar** (Daulat et al. 2024; Laven 2024). Ya está en el modelo táctico. Falta
   llevarlo al plan de reposición.

## 7. Preguntas de la comisión que esta revisión ayuda a responder

- **"¿De dónde sale tu regla de reposición?"** Es el umbral de Shamir y Howard (1979), generalizado por Loganathan et
  al. (2002). La DP la aplica con la λ proyectada.
- **"Tus costos unitarios son débiles; ¿la conclusión depende de ellos?"** No. Con k de Norteamérica (16-28 m) y tasas
  de 3 a 7 %, la reposición óptima cubre menos del 2 % de la red AP hasta 2075 en la curva base (T7_6).
- **"¿Por qué no usaste LEYP o un modelo más moderno?"** Con nueve años de historia, Martins et al. (2013) muestran que
  LEYP sobreestima. Además la NB es la distribución que genera LEYP. Para el largo plazo, Caradot et al. (2018a)
  desaconsejan el ML.
- **"¿El piso de Canadá aplica a Chile?"** Viene de una red que se renueva al ~1 % y de un material joven. Con 0,4 % y
  asbesto cemento de 40-60 años, Chile debería crecer más rápido. Por eso reporto 1,4 % y la curva alta. La decisión
  económica no cambia con el piso.
- **"¿No será que los tubos viejos simplemente son buenos?"** Es supervivencia selectiva (Scheidegger et al. 2013;
  Laven 2024): los malos ya se repusieron. Mis pendientes en tubos viejos son una cota inferior.
- **"¿Esto es un problema de Chile o de la regulación por empresa modelo?"** De la regulación que remunera sin exigir
  ejecución ni medir condición. Ofwat reconoció lo mismo en el Reino Unido. En Chile, Bruna y Gómez-Lobo (2020) estiman
  0,49 % de inversión en redes AP.

## Referencias

Ana, E. V., y Bauwens, W. (2010). Modeling the structural deterioration of urban drainage pipes: the state-of-the-art in statistical methods. *Urban Water Journal*, 7(1), 47-59.

AWWA (2001). *Reinvesting in Drinking Water Infrastructure: Dawn of the Replacement Era*. American Water Works Association.

Barfuss, S. L. (2023). *Water Main Break Rates in the USA and Canada: A Comprehensive Study*. Utah Water Research Laboratory, Utah State University. https://digitalcommons.usu.edu/water_rep/682

Bruna, R., y Gómez-Lobo, A. (2020). *Regulación del sector sanitario: revisión del sector, desafíos futuros y propuestas de cambios*. CentroCompetencia (CeCo). https://centrocompetencia.com/wp-content/uploads/2020/04/Bruna-y-Gómez-lobo_Regulación-del-sector-sanitario.pdf

Caradot, N., Rouault, P., Clemens, F., y Cherqui, F. (2017). Evaluation of uncertainties in sewer condition assessment. *Structure and Infrastructure Engineering*, 13(11), 1389-1399.

Caradot, N., Sonnenberg, H., Kropp, I., Ringe, A., Denhez, S., Hartmann, A., y Rouault, P. (2017). The relevance of sewer deterioration modelling to support asset management strategies. *Urban Water Journal*, 14(10), 1007-1015.

Caradot, N., Riechel, M., Fesneau, M., et al. (2018a). Practical benchmarking of statistical and machine learning models for predicting the condition of sewer pipes in Berlin, Germany. *Journal of Hydroinformatics*, 20(5), 1131-1147.

Carrión, A., Solano, H., Gamiz, M. L., y Debón, A. (2010). Evaluation of the reliability of a water supply network from right-censored and left-truncated break data. *Water Resources Management*, 24(12), 2917-2935.

Daulat, S., Rokstad, M. M., Bruaset, S., Langeveld, J., y Tscheikner-Gratl, F. (2024). Evaluating the generalizability and transferability of water distribution deterioration models. *Reliability Engineering & System Safety*, 241, 109611.

Dawood, T., Elwakil, E., Novoa, H. M., y Delgado, J. F. G. (2020). Artificial intelligence for the modeling of water pipes deterioration mechanisms. *Automation in Construction*, 120, 103398.

Egger, C., Scheidegger, A., Reichert, P., y Maurer, M. (2013). Sewer deterioration modeling with condition data lacking historical records. *Water Research*, 47(17), 6762-6779.

Engelhardt, M., Skipworth, P., Savic, D. A., Cashman, A., Walters, G. A., y Saul, A. J. (2002). Determining maintenance requirements of a water distribution network using whole life costing. *Journal of Quality in Maintenance Engineering*, 8(2), 152-164.

Folkman, S. (2018). *Water Main Break Rates in the USA and Canada: A Comprehensive Study*. Utah State University Buried Structures Laboratory.

Gómez-Lobo, A., y Vargas, M. (2001). *La regulación de las empresas sanitarias en Chile: una revisión del caso de EMOS y una propuesta de reforma regulatoria*. Documento de trabajo, Departamento de Economía, Universidad de Chile.

Herz, R. K. (1996). Ageing processes and rehabilitation needs of drinking water distribution networks. *Journal of Water Supply: Research and Technology - AQUA*, 45(5), 221-231.

Jenkins, L., Gokhale, S., y McDonald, M. (2014). Comparison of pipeline failure prediction models for water distribution networks with uncertain and limited data. *Journal of Pipeline Systems Engineering and Practice*, 6(2), 04014012.

Kleiner, Y., Adams, B. J., y Rogers, J. S. (1998). Long-term planning methodology for water distribution system rehabilitation. *Water Resources Research*, 34(8), 2039-2051.

Kleiner, Y., y Rajani, B. (2001). Comprehensive review of structural deterioration of water mains: statistical models. *Urban Water*, 3(3), 131-150.

Kley, G., y Caradot, N. (2013). *Review of sewer deterioration models* (SEMA D1.2). Kompetenzzentrum Wasser Berlin.

LaRiviere, J., Wichman, C. J., y Cunningham, B. (2016). *Clustered into control: causal impacts of water infrastructure failure*. Resources for the Future, documento de trabajo.

Laven, K. (2024). *Practical Application of Machine Learning to Water Pipe Failure Prediction* [Tesis doctoral, University of Waterloo]. http://hdl.handle.net/10012/20679

Le Gat, Y. (2014). Extending the Yule process to model recurrent pipe failures in water supply networks. *Urban Water Journal*, 11(8), 617-630.

Le Gat, Y. (2016). *Recurrent Event Modeling Based on the Yule Process: Application to Water Network Asset Management*. ISTE / Wiley.

Loganathan, G. V., Park, S., y Sherali, H. D. (2002). Threshold break rate for pipeline replacement in water distribution systems. *Journal of Water Resources Planning and Management*, 128(4), 271-279.

Mailhot, A., Poulin, A., y Villeneuve, J.-P. (2003). Optimal replacement of water pipes. *Water Resources Research*, 39(5), 1136.

Martins, A., Leitão, J. P., y Amado, C. (2013). Comparative study of three stochastic models for prediction of pipe failures in water supply systems. *Journal of Infrastructure Systems*, 19(4), 442-450.

Nafi, A., y Kleiner, Y. (2010). Scheduling renewal of water pipes while considering adjacency of infrastructure works and economies of scale. *Journal of Water Resources Planning and Management*, 136(5), 519-530.

Rajani, B., y Kleiner, Y. (2001). Comprehensive review of structural deterioration of water mains: physically based models. *Urban Water*, 3(3), 151-164.

Scheidegger, A., Scholten, L., Maurer, M., y Reichert, P. (2013). Extension of pipe failure models to consider the absence of data from replaced pipes. *Water Research*, 47(11), 3696-3705.

Scheidegger, A., Leitão, J. P., y Scholten, L. (2015). Statistical failure models for water distribution pipes - A review from a unified perspective. *Water Research*, 83, 237-247.

Shamir, U., y Howard, C. D. D. (1979). An analytic approach to scheduling pipe replacement. *Journal AWWA*, 71(5), 248-258.

Snider, B. (2021). *Preparing for the replacement era: understanding North America's aging water distribution systems* [Tesis doctoral, University of Guelph].

Tscheikner-Gratl, F., Caradot, N., Cherqui, F., et al. (2019). Sewer asset management - state of the art and research needs. *Urban Water Journal*, 16(9), 662-675.

Walski, T. M., y Pelliccia, A. (1982). Economic analysis of water main breaks. *Journal AWWA*, 74(3), 140-147.

Water UK (2024). *Infrastructure health in the water sector: summary from Water UK*. https://water.org.uk/sites/default/files/2024-09/Infrastructure%20health%20-%20summary%20from%20Water%20UK_1.pdf

Winkler, D., Haltmeier, M., Kleidorfer, M., Rauch, W., y Tscheikner-Gratl, F. (2018). Pipe failure modelling for water distribution networks using boosted decision trees. *Structure and Infrastructure Engineering*, 14(10), 1402-1411.

Yerri, S. R. (2016). *Empirical Analysis of Large Diameter Water Main Break Consequences* [Tesis de magíster, Clemson University]. https://open.clemson.edu/all_theses/2427
