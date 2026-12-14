# Limitaciones, sensibilidades y hoja de ruta

Este documento cierra la revisión de diciembre de 2026 (pendientes C1–C37, P1–P9 e I1–I2). Para cada punto dice qué se hizo:

- **Hecho:** se corrigió o se calculó, y el resultado está en el código y en el informe.
- **Declarado:** no se puede resolver con la información disponible. El informe lo dice explícitamente, con su efecto probable.
- **Hoja de ruta:** mejora que requiere datos o tiempo nuevos. Queda abajo, en orden de valor por costo, para quien retome el trabajo.

El criterio fue no dejar en el informe ninguna afirmación que no se pueda respaldar con los datos o con una fuente.

## 1. Resultado de la revisión

### Modelo de costos

| Código | Tema | Decisión | Resultado o razón |
|---|---|---|---|
| C1 | Criterio C contradice la sección 1.4 | Hecho | Indicador principal: % de la red sobre 75 años por escenario (`colapso_C_red_sobre_vida_util.csv`). AP, cinco empresas: inercial 8,9% (2050) y 40,9% (2075); tarifario 4,7% y 10,3%. La razón reposición / (red/75) queda como indicador secundario. |
| C2 | Agua perdida (ANF) | Hecho como valor de equilibrio + Declarado | `08_costos_evitados.py`. Si reponer elimina el 10% de la pérdida física atribuida al metro, el m³ tendría que valer 6.100–18.100 $ (3 a 7 veces la tarifa). Con 30%, entre 1,0 y 2,4 veces la tarifa. Con 100%, menos que la tarifa. No se conoce f ni si las fugas son proporcionales a las fallas. |
| C3 | Muestra de teleinspección elegida por obstrucciones | Hecho | Sección 7.10 reescrita: el contraste mide el orden dentro de tramos ya obstruidos y no permite concluir sobre toda la red. Km inspeccionados / red AS: AA 2,4%, Essbio 0,6%, el resto 0,1% o menos (`T_itv_5`). |
| C4 | Penalidad ρ | Hecho | Sin ρ, el equilibrio para la tasa observada cambia poco (brecha mediana AP 25,1 contra 25,7; Suralis AP baja 17%); para el 1,33% baja entre 6% y 24%. Se mantiene como regla heredada de Jara. |
| C5 | Valor residual | Hecho | `sens_valor_residual.csv`. Baja el VP del tarifario 17% a 35 años, 7% a 50 y 1,5% a 75, y el del inercial 15%, 6% y 1%. El orden de los escenarios no cambia. |
| C6 | Costo por diámetro | Declarado | Diferenciar solo cR por diámetro, sin el costo de reparar por diámetro, sesgaría k hacia abajo en las matrices grandes. Sin datos de cF por diámetro no se hace. |
| C7 | La red no crece | Declarado | Las cohortes nuevas no cambian la decisión sobre la red existente (la optimización es por cohorte). Sí aumentan las fallas y los activos totales. |
| C8 | PVC AS supera al hormigón reemplazado | Revisado: no aplica | El PVC nuevo (200 mm) alcanza a los 36 años la tasa que tenía el hormigón al reponerlo (edad 46), pero queda siempre bajo la tasa que habría tenido el hormigón sin reponer. La regla "renovar no empeora el tubo" (mín. entre ambas) no se activa. |
| C9 | "5% nadie lo podría ejecutar" | Hecho | Reescrito: "un ritmo muchas veces mayor que el que hoy ejecutan las empresas". |
| C10 | 1,33% como hallazgo | Hecho | Se presenta como identidad que ayuda a interpretar; el hallazgo es el costo de suavizar (97 contra 57 millones de UF). |
| C11, C12 | Pavimentación a costo cero; 17 meses de las gerencias | No aplica al informe | No aparecen en el informe. No usarlos en la presentación sin fuente. |
| C13 | "Fallas exponenciales" | Hecho | El informe ya dice que el crecimiento es moderado. Revisar la presentación. |
| C14 | Tres mediciones de la reposición | Declarado | El inercial usa la serie 0209. Con la cota inferior del catastro (0,21%), el inercial cuesta menos y la red envejece más: la conclusión se refuerza. |
| C15 | El modelo no explica que las empresas repongan algo | Hecho (discusión) | Evidencia de que el costo por falla del modelo es un piso: faltan compromisos del Plan de Desarrollo, reclamos y compensaciones. Las obras coordinadas con pavimentación no se mencionan porque el PR032 no permite verificarlas (C11). |
| C16 | Cuenta privada contra social | Parcial | En vez de una cuenta social con valores supuestos, se reportan valores de equilibrio del agua y de los cortes, y la compensación legal. |
| C17 | Compensación a clientes | Hecho | La Ley 19.496 (art. 25 A) obliga a descontar 10 veces la cuenta diaria por día sin suministro ante suspensiones injustificadas. Por corte: 9 a 23 UF si se paga proporcional a las horas, y 59 a 133 UF si se paga el día completo. Con el día completo, la brecha mediana AP baja de 25,7 a 11,5 veces. |
| C18 | "4 millones de UF al año" | Hecho | Se presenta como orden de magnitud con la red y los costos reales; la tarifa remunera la red de la empresa modelo, que no se analizó. |
| C19 | Partida de reparación del estudio tarifario | Hoja de ruta | Falta saber a cuántas fallas corresponde. |
| C20 | Costos reales constantes | Declarado | Si reparar subiera 1% real al año más que reponer, en 50 años k sería 1,6 veces el actual, lejos de 17 a 63. |
| C21, C22 | Qué incluye el monto del PR032; economías de escala | Declarado | Si cR está subestimado, la conclusión se refuerza. Las economías de escala no se pueden medir con el PR032. |
| C23 | Rehabilitación sin zanja | Hoja de ruta | |
| C24 | Costo de reparar fijo | Declarado | El tornado cubre 27,5 a 75 UF (brecha 17 a 47 veces). |
| C25 | Arranques | Declarado | Al reponer la matriz se renuevan sus arranques: el beneficio está subestimado. Sin el PR013 completo no se cuantifica. |
| C26 | Multa media contra multa marginal | Declarado | La multa media sobrestima la marginal: incluirla favorece reponer y aun así no cierra la brecha. |
| C27 | Error de la serie 0801 | Correo al supervisor | |
| C28 | Impuestos | Declarado | Después de impuestos reparar es aún más conveniente: refuerza la conclusión privada. |
| C29 | Vida contable | Hoja de ruta | |
| C30, C31 | ROA y procesos tarifarios | Declarado | |
| C32 | Sin restricciones de presupuesto ni capacidad | Declarado | Como el óptimo es casi no reponer, las restricciones no cambian el resultado. |
| C33 | Valor esperado y criticidad | Declarado | Cambia dónde conviene reponer, no cuánto. |
| C34 | Tornado | Hecho | `09_sensibilidades.py`, figura F7_4. Solo el agua perdida, valorada a la tarifa, puede cerrar la brecha. Los demás supuestos la dejan entre 11 y 47 veces. |
| C35 | Gestión de presión | Hoja de ruta | |
| C36 | Representatividad | Hecho | Las cinco empresas atienden al 71% de los clientes regulados (0103) y tienen el 67% de la red de alcantarillado (0113). |
| C37 | Causa de la baja rentabilidad de Suralis y Aguas del Valle | Declarado | Fuera del alcance. |

### Modelo de fallas

| Código | Tema | Decisión | Resultado o razón |
|---|---|---|---|
| P1 | Pendiente de edad común a las cinco empresas | Probado + Declarado | `pendiente_por_empresa.py`: se rechaza la pendiente común (AP F = 10 con 15 gl; AS F = 21 con 12 gl; p < 0,001). En PVC AP va de 1,1% a 8,2% anual según la empresa. Aun con 8,2%, el PVC de Suralis (0,06 fallas/km) tardaría unos 65 años en alcanzar el umbral económico. Volver a estimar la cadena con pendientes por empresa queda en la hoja de ruta. |
| P2 | Fallas de HDPE en el año de instalación | Medido + Declarado | 434 de 4.775 fallas de HDPE AP (9,1%) ocurren a edad 0 (0,42 fallas/km contra 0,13 a los 5–10 años). Excluirlas baja la tasa del HDPE nuevo cerca de 8% y sube el beneficio de reponer asbesto cemento en una proporción similar (de 0,136 a ~0,147 fallas/km evitadas). |
| P3 | Supervivencia selectiva | Hecho (redacción) | Se puede corregir en parte con los catastros anuales 2017–2025, que identifican los tubos retirados desde 2018. Queda en la hoja de ruta. |
| P4 | Validación con un solo año | Declarado | Un año no valida una proyección a 75. La proyección de largo plazo descansa en el piso y en las sensibilidades. |
| P5 | Longitud como exposición | Declarado | Es la práctica estándar; un coeficiente menor que 1 cambiaría el reparto entre tramos, no el total. |
| P6 | Desgaste de 2% | Hoja de ruta | Las sensibilidades del piso (0,5% y 1,4%) y la curva alta ya acotan el efecto. |
| P7 | "Árboles: 0 de 9 curvas válidas" | Hecho (redacción) | La afirmación se acota a árboles sin restricción de monotonía. |
| P8 | Variables del lugar | Hoja de ruta | |
| P9 | Nivel fijado en 2024 | Declarado | En 2025, las fallas observadas fueron entre 87% y 126% de las predichas según la empresa: esa es la incertidumbre del nivel. |

### Informe

| Código | Decisión |
|---|---|
| I1 | Hecho: observaciones del profesor co-guía; obstrucciones de colector (no uniones); Anexo A con los campos usados; escenarios sin número fijo; ventana AS 2021–2024; km 29.442/22.047; AUC 0,808; renovación 0,21%; umbral ln(1+r)/k; cita de la Ley 18.902. |
| I2 | Hecho: glosario en las páginas preliminares. |

## 2. Lo que no se sabe y cómo saberlo

| Incógnita | Efecto en el resultado | Cómo se sabría |
|---|---|---|
| Costo real de cada reparación | Central: define k. Lo mitiga el análisis con valores de referencia | Costo por orden de trabajo en el PR013 |
| Fracción de la pérdida física que elimina la reposición (f) y si las fugas son proporcionales a las fallas | Es la única incógnita que puede cerrar la brecha | ANF por sector y caudal mínimo nocturno antes y después de reponer |
| Valor del m³ perdido | Igual que la anterior | Costo marginal de producción por empresa; valor de escasez en sequía |
| Qué cortes compensan las empresas por la Ley 19.496 | Puede reducir la brecha a la mitad | Información de las empresas o del SERNAC |
| Valor de una hora sin servicio | Solo afecta la cuenta social | Literatura de valoración |
| Fallas y tubos retirados antes de 2017 | Las tasas de los tubos antiguos son un mínimo | Catastros 2008–2016 y registros antiguos |
| Año de instalación real (8% dudoso) | Edad y necesidad por edad | Validación con las empresas |
| Estado estructural del alcantarillado | Los costos AS son un mínimo | Teleinspección por muestreo aleatorio, no por ranking de obstrucciones |
| Qué remunera la tarifa en km y UF | La brecha de ~4 millones de UF al año es un orden de magnitud | VNR de redes de cada estudio tarifario |
| Reposición real (0209, PR032 o catastro) | Escenario inercial | Definición común y auditoría |

## 3. Hoja de ruta (en orden de valor por costo)

1. **PR013 con el costo de cada reparación** y, en AS, el motivo de cada evento. Corrige el insumo más débil con costo administrativo.
2. **ANF por sector y presión de operación.** Mide f y el valor de reponer por agua perdida, que es lo único que hoy puede cambiar la conclusión.
3. **Volver a estimar el modelo de fallas**:
   - pendiente por empresa × material (P1);
   - sin las fallas del año de instalación (P2);
   - nivel recalibrado a 2025 (P9);
   - validación de origen móvil 2023–2025 (P4).
   Después, correr `correr_todo.sh` completo: el modelo de costos lee los λ desde los insumos.
4. **Corrección parcial de la supervivencia selectiva** con los catastros anuales 2017–2025 y, si se obtienen, los de 2008–2016 (P3).
5. **Anexos tarifarios:** VNR de redes, partida de reparación y número de fallas de la empresa modelo (C18, C19).
6. **Teleinspección aleatoria** en hormigones de más de 50 años, para un modelo de condición en AS.
7. **Costo de reponer y de reparar por diámetro** (C6, C24) y opción de rehabilitación sin zanja (C23).
8. **Restricciones de presupuesto y capacidad** en la optimización (LP de Jara con restricciones), una vez que el óptimo no sea trivial.
9. **Variables del lugar** (suelo, napa) para priorizar tramos (P8).
