# Modelo de costos: ecuaciones, criterios de colapso y resultados

Cifras de la corrida del 10-12-2026 (curva base, costos base, sin multas salvo que se diga). Se regeneran con
`bash correr_todo.sh`; las tablas están en `resultados/analisis/fase7/`.

## 1. Simulación de la red (`03_modelo_costos/motor.py`)

Estado x[i, a]: metros de la cohorte i (empresa × material × diámetro) con edad a, en el año base. Cada año t:

- fallas esperadas: F_t = Σ_i Σ_a λ[i, a] · x[i, a], con λ de la binomial negativa (fallas por metro-año);
- se reponen y[i, a] metros según el escenario; lo repuesto entra con edad 0 a la cohorte de destino
  (AP: asbesto cemento y fierro fundido → HDPE; AS: cemento comprimido y hormigones → PVC) y el resto envejece un año;
- % de la red con al menos una falla = Σ x · P(≥1) / Σ x, con P(≥1) = 1 − (1 + λ·l/θ)^(−θ) promediado en 10 cuantiles
  del largo de tramo (θ: AP 0,079; AS 0,140). Calza con lo observado (AP 1,51 % en 2025 vs 1,52 % proyectado en 2026).

## 2. Costos (`02_costos.py`, `calculo.py`)

- OPEX_t = F_t × (c_F + m), con c_F el costo por evento y m la multa esperada por evento (caso "con multas").
- CAPEX_t = R_t × 1.000 × c_R, con R_t los km repuestos y c_R el costo por metro de la empresa (PR032).
- VP_H = Σ_{t ≤ H} (OPEX_t + CAPEX_t) / 1,07^(t−1), con H = 35, 50 y 75 años.
- **Costo mínimo** (formulación de Jara, 2025): minimiza el valor presente de reparar + reponer + una penalidad por
  vida remanente ρ(a) = máx(0, (75 − a)/75). Sin restricciones que acoplen cohortes, el LP se separa por cohorte y lo
  resuelvo exacto con programación dinámica (horizonte interno de 150 años). **La decisión depende solo de
  k = c_F / c_R** (metros de tubo que cuesta reparar una falla), así que el resultado se puede leer para cualquier
  valor de referencia de k, sin depender de los costos de cada empresa.

## 3. Escenarios

| Escenario | Reposición |
|---|---|
| Sin reposición | 0 (solo se reparan fallas) |
| Inercial (riesgo / edad) | tasa observada 2023-2025 de cada empresa (serie 0209); primero lo que más falla por km, o lo más antiguo |
| Bajo 0,5 % y 1 % | tasas fijas de la formulación de Jara |
| Tarifario | 1,33 % anual (vida útil de 75 años) |
| Necesidad por edad | todo lo que cumple 75 años |
| Costo mínimo | el óptimo de la sección 2 |

## 4. Resultados

### Valor presente, 5 empresas, AP + AS (MM UF)

| Escenario | 35 años | 50 años | 75 años | 50 años con multas |
|---|---|---|---|---|
| Sin reposición = costo mínimo | 7,46 | 8,19 | 8,59 | 10,35 |
| Inercial (riesgo) | 37,40 | 39,98 | 41,20 | 41,96 |
| Necesidad por edad | 50,34 | 57,39 | 60,85 | 59,37 |
| Necesidad por edad suavizada (tasa constante) | 90,93 | 96,92 | 99,69 | 98,64 |
| Tarifario 1,33 % | 91,27 | 97,28 | 100,07 | 98,96 |

Con los costos directos de hoy, el costo mínimo es no reponer, en todas las empresas, redes, curvas, niveles de costo
y horizontes. Las multas suben el OPEX ~25 % y no cambian el orden.

### Costo de equilibrio (50 años)

Cuánto tendría que costar un evento para que lo óptimo fuera reponer como hoy (tasa observada) o al 1,33 %:

| | k actual (m) | Equilibrio, tasa observada | Equilibrio, 1,33 % |
|---|---|---|---|
| AP (rotura, hoy 50 UF) | 5,9-8,1 | 862-3.139 UF (17 a 63 veces) | 2.363-6.493 UF (47 a 130 veces) |
| AS (obstrucción, hoy 5,5 UF) | 0,4-0,8 | 220-633 UF (40 a 116 veces) | 377-990 UF (69 a 181 veces) |

El óptimo empieza a reponer recién con k de 50 a 200 m en AP y de 20 a 30 m en AS (figura F7_1), muy lejos del k actual. Ni suponiendo que todas las
obstrucciones fueran colapsos (100 UF) se llega al equilibrio de AS.

### Umbral con valores de referencia (T7_6, F7_3)

La regla k·λ ≥ ln(1+r) es el umbral de Shamir y Howard (1979). Como k no tiene moneda, lo tomé también de Norteamérica:
~16 m (Barfuss 2023) y 17,5-28 m (Snider 2021). Lo crucé con r de 3 %, 4,2 %, 6 % y 7 %. Con cualquier combinación, menos
del 2 % del largo de la red AP queda sobre el umbral hasta 2075 en la curva base. Con el umbral técnico de AWWA
(0,125 roturas/km/año), en cambio, el 60 % de la red AP ya lo supera hoy, el 81 % en 2050 y el 90 % en 2075.

### Suavizar el CAPEX

Reponer según la edad (necesidad_75) exige cerca de 0,3 %/año en 2026-2035, 2,2 % en 2046-2055 y picos de 5 %. Repartir
el mismo total a tasa constante (necesidad_suavizada) da 1,33 % en AP y 1,32 % en AS: en 75 años toda la red actual
cumple su vida útil, así que la regla tarifaria es la necesidad por edad suavizada en un ciclo de vida. El costo de
suavizar es adelantar inversión: a 50 años, 96,9 MM UF frente a 57,4.

### Sensibilidad al piso de crecimiento (el supuesto de Canadá)

| Curva | Fallas AP 2060 / 2026 | Fallas AP 2100 / 2026 | Equilibrio AP, tasa observada |
|---|---|---|---|
| Piso 0,5 % | 1,72 | 2,32 | 864-3.281 UF |
| Piso 0,87 % (base) | 1,74 | 2,51 | 862-3.139 UF |
| Piso 1,4 % | 1,85 | 3,26 | 808-2.929 UF |
| Alta (sin acotar) | 1,98 | 5,00 | 511-2.100 UF |

El piso cambia mucho las fallas después de 2060, pero poco la decisión: incluso con la curva alta el costo de
equilibrio es 10 a 42 veces el actual (16 a 59 con piso 1,4 %). La conclusión de costos no depende del supuesto de Canadá; la proyección de
fallas de largo plazo, sí.

## 5. Criterios de colapso (`05_colapso.py`)

No hay un umbral único de "colapso". Uso uno por familia de criterios, todos con respaldo (aprobados por el supervisor
el 04-12-2026):

- **A. Económico**: primer año en que el valor presente acumulado de seguir como hoy supera al de una estrategia
  preventiva (Shamir y Howard, 1979; Walski y Pelliccia, 1982; Snider, 2021). En valor presente.
- **B. Financiero**, sobre el ROA proyectado ("tendencia + delta"):
  - B1: ROA < 7 %, la tasa mínima de costo de capital de la empresa modelo (DFL 70, art. 5). Señal regulatoria.
  - B2: ROA después de impuestos < 4,2 % real, el costo de capital del agua regulada en el Reino Unido (CMA, 2026;
    Ofwat 3,97 %; empresas de agua de EE.UU. 4,93 %, Damodaran, 2026). Es la alternativa del inversionista: bajo ese
    umbral nadie compraría la empresa a su valor libro. La rentabilidad negativa es el caso obvio; este umbral recoge
    que en la práctica el límite está antes, en un valor positivo cercano al costo de capital internacional.
  - B3: ROA < 0 o tres años seguidos de margen de caja negativo (insolvencia operacional).
- **C. Estado de la red** (revisado el 13-12-2026): indicador principal = % de la red que supera la vida útil de 75 años,
  por escenario y año (`colapso_C_red_sobre_vida_util.csv`), comparado con el que deja la propia regla tarifaria. La
  razón reposición / (red / 75) (Asset Sustainability Ratio de Australia Occidental, umbral 90 %) queda como
  complemento: su denominador supone que la red se renueva desde el primer año, así que marca igual a una red joven
  que a una vieja (contradice la sección 1.4 del informe si se usa como criterio principal).

Contexto: el ROA de 2025 va de 3,2 % (Aguas del Valle) a 7,3 % (Aguas Andinas), con 6,0 % de promedio del sector
(serie 0312); la tasa de costo de capital calculada en los estudios tarifarios promedió 5,4 % entre 2006 y 2019, bajo el
piso legal de 7 %.

### Resultado con la reposición actual (escenario inercial)

| Empresa | A: vs tarifario | B1 (< 7 %) | B2 (< 4,2 % d. imp.) | B3 | C: AP (razón) | C: AS (razón) |
|---|---|---|---|---|---|---|
| Aguas Andinas | no ocurre | no ocurre | no ocurre | no ocurre | 0,34 | 0,43 |
| Essbio | no ocurre | desde 2026 | no ocurre | no ocurre | 0,43 | 0,35 |
| Esval | no ocurre | desde 2026 | no ocurre | no ocurre | 0,24 | 0,43 |
| Suralis | no ocurre | 2038 | no ocurre | no ocurre | 0,39 | 0,20 |
| Aguas del Valle | no ocurre | desde 2026 | desde 2026 | no ocurre | 0,14 | 0,21 |

% de la red sobre 75 años con el inercial (curva base), contra el tarifario:

| | AP 2050 | AP 2075 | AS 2050 | AS 2075 |
|---|---|---|---|---|
| Inercial (cinco empresas) | 8,9 | 40,9 | 12,1 | 36,1 |
| Tarifario 1,33 % | 4,7 | 10,3 | 7,5 | 12,5 |

Lectura: con los costos directos de las fallas, seguir como hoy no lleva a ninguna empresa al colapso financiero antes
de 2100 (A y B3 no ocurren). Lo que sí ocurre es que todas reponen entre 14 % y 43 % de lo que exige la vida útil
(criterio C): la red se consume más rápido de lo que se repone, y el costo de eso no aparece en sus resultados porque
las fallas son baratas de reparar. Aguas del Valle ya está bajo el costo de capital internacional (B2) con la reposición
actual: es la única cuyo reclamo de rentabilidad se sostiene en sus números.

Si las empresas repusieran al 1,33 % con la tarifa de hoy (ROA proyectado, figura F7_2), Aguas Andinas pasaría de
7,3 % a 3,7 % en 2100 y cruzaría B2 cerca de 2050; Esval y Essbio antes. Es la otra cara del modelo de empresa
eficiente: la tarifa remunera la reposición de la empresa modelo pero no la exige, y cada metro que no se repone es
rentabilidad.

### Contraste con la teleinspección (alcantarillado)

En los colectores inspeccionados con cámara (los que más se obstruyen, elegidos por cada empresa), el 71 % de los de
Aguas Andinas y el 26 % de los de Essbio tienen nota de condición 4 o 5. Dentro de ese grupo ya preseleccionado, la
tasa que predice el modelo ordena la condición estructural (AUC 0,69 en Aguas Andinas, 0,62 en Essbio, 0,65 en Esval),
y el historial de obstrucciones no la ordena (AUC 0,48-0,59). Es evidencia de que las obstrucciones recurrentes en
colectores viejos tienen un componente estructural, que el modelo por edad y material captura.


## 7. Costos que no paga la empresa y sensibilidades (`08_costos_evitados.py`, `09_sensibilidades.py`)

Revisión de diciembre de 2026 (detalle en `docs/09_limitaciones_y_hoja_de_ruta.md`):

- **Agua perdida y cortes:** no se les asigna un valor supuesto. Se calcula el valor de equilibrio: cuánto tendría que
  valer el m³ perdido (según la fracción f de la fuga que elimina la reposición) o una hora de corte por cliente para
  que reponer al ritmo actual conviniera. AP, 50 años: con f = 0,1 el m³ tendría que valer 3 a 7 veces la tarifa media;
  con f = 1, menos que la tarifa. Supuesto: la fuga de un metro es proporcional a su tasa de fallas (no verificable sin
  ANF por sector).
- **Compensación Ley 19.496, art. 25 A:** 9 a 23 UF por corte si se paga proporcional a las horas; 59 a 133 UF si se
  paga el día completo.
- **Sin ρ:** el equilibrio para la tasa observada cambia poco (mediana AP 25,7 → 25,1 veces); para el 1,33 % baja 6–24 %.
- **Valor residual:** baja el VP del tarifario 17 % (35 años), 7 % (50) y 1,5 % (75); no cambia el orden.
- **Tornado (F7_4):** cada supuesto por separado deja la brecha mediana AP entre 11 y 47 veces; solo el agua perdida
  valorada a la tarifa puede llevarla bajo 1.
- **Todos los supuestos a la vez (`sens_combinado.csv`):** rotura de 75 UF + multa media + compensación de día completo,
  reponer 30 % más barato, curva alta, r = 4,2 % y sin ρ. La brecha baja a 1,6 (1,2 a 4,6 según la empresa): sigue sobre
  1, pero cerca. Con agua perdida f = 0,1 valorada a la tarifa, la mediana baja a 0,75 (tres de cinco empresas bajo 1).
- **Horizonte (`sens_horizonte.csv`):** el horizonte no cambia el óptimo, solo el periodo en que se promedia su
  reposición. Como el óptimo repone a saltos y en años distintos según la empresa, la brecha no es monótona con el
  horizonte (mediana 23,5 / 25,7 / 23,2 a 35 / 50 / 75 años).
- **Reposición correctiva (`sens_correctiva.csv`):** cota en que toda la reposición actual se decide después de una
  rotura y se carga a las fallas de agua potable: 12 a 35 m de tubo por falla, k de ~7 a 19-42 m y brecha de 5,8 a
  11,2 (50 años). Es pesimista para la conclusión: el PR032 registra obras planificadas y no se reconoce que el tramo
  repuesto deja de fallar.
- **Criterio C** se presenta en el informe como "envejecimiento de la red": mide edad, no condición, y su costo no se
  valoriza.
