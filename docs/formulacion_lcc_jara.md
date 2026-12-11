# Formulación del modelo LCC tal como está implementada en el código de Daniel Jara

**Fuente:** `daniel/proyecto_redes_ap_flujo_principal-2/code/03_modelo_programacion_lineal_pyomo.ipynb`. Abreviado **NB03**. Las referencias van como *celda.línea*: «14.025» es la celda 14, línea 25. El cuaderno no tiene números de línea globales.

Los insumos se construyen en `code/01_modelo_predictivo_glm.Rmd`, abreviado **GLM01**, con número de línea del archivo.

El código resuelve cinco escenarios independientes (NB03 02.043–02.049, 10.011–10.015). Todos comparten la función objetivo y las restricciones base. Cada escenario agrega exactamente una restricción de política (NB03 14.065, 16.001–16.032).

## 1. Conjuntos e índices

| Símbolo | Definición | Código |
|---|---|---|
| $\mathcal{I}$ | Cohortes $i$ (material × diámetro en Jara; empresa × material × diámetro en los insumos de esta memoria). | NB03 08.008, 14.003 |
| $\mathcal{A}=\{a_{\min},\dots,a_{\max}\}$ | Edades, tomadas de la grilla de `lambda_age` (0 a 200 años). | NB03 08.009, 08.011–08.012, 14.005 |
| $\mathcal{T}=\{1,\dots,H\}$ | Años del horizonte, con $H = 100$. | NB03 02.026, 08.010, 14.004 |
| $\mathcal{S}(i)\subseteq\mathcal{I}$ | Cohortes de origen cuya longitud reemplazada entra a la cohorte $i$. Por defecto $\mathcal{S}(i)=\{i\}$. El asbesto cemento se reemplaza por HDPE del mismo diámetro, o por fierro fundido si no hay HDPE de ese diámetro. | NB03 08.044–08.057; GLM01 516–535 |

## 2. Parámetros

| Símbolo | Definición | Valor o fuente | Código |
|---|---|---|---|
| $\lambda_{i,a}$ | Fallas esperadas por metro y año de la cohorte $i$ a la edad $a$. | `lambda_age.lambda_per_m` | NB03 06.001, 08.016–08.019, 14.007 |
| $c^{F}_{i}$ | Costo por falla de la cohorte $i$. | Regresión cuadrática en el diámetro sobre `relacion-costos.xlsx`, multiplicada por `FACTOR_C_FALLA` = 1,0 | NB03 02.030, 08.021–08.024, 14.008; GLM01 541–560 |
| $c^{R}_{i}$ | Costo de reemplazo por metro de la cohorte $i$. | Ídem | NB03 08.026–08.029, 14.009; GLM01 552, 560 |
| $X^{0}_{i,a}$ | Metros de la cohorte $i$ con edad $a$ al inicio. | `edad_inicial.long_block` | NB03 06.002, 08.036–08.041, 14.011 |
| $L_i$ | Longitud total de la cohorte $i$. | `longitudes.L_c` | NB03 08.031–08.034, 14.010 |
| $\bar L=\sum_i L_i$ | Longitud total de la red. | | NB03 08.042 |
| $r$ | Tasa de descuento. | 0,07 | NB03 02.027, 10.004 |
| $\delta_t$ | Factor de descuento, $\delta_t = (1+r)^{-(t-1)}$. | | NB03 12.008–12.010, 14.012 |
| $V$ | Vida técnica para la penalización de vida remanente. | 75 años | NB03 12.001 |
| $\rho_a$ | Fracción de vida remanente, $\rho_a=\max\{0,(V-a)/V\}$. | | NB03 12.004–12.005 |
| $F^{\max}$ | Tope de fallas esperadas al año (escenario `fallas_max`). | 1.853 | NB03 02.031, 16.003 |
| $\bar a^{\max}$ | Edad promedio máxima (escenario `edad_prom`). | 42 años | NB03 02.032, 16.012 |
| $f$ | Fracción mínima de la red repuesta al año (escenarios `km_min_*`). | 0,005; 0,010; 0,0133 | NB03 02.033–02.037, 16.022–16.023 |

`CAPEX_REF` y `OPEX_REF` (NB03 02.039–02.041, 14.014–14.016) se declaran como parámetros pero no entran al objetivo ni a las restricciones. Solo se guardan en `refs.csv` (NB03 18.074–18.084). La longitud $L_i$ también se declara (14.010), pero las restricciones solo usan su suma $\bar L$.

## 3. Variables de decisión

| Símbolo | Definición | Código |
|---|---|---|
| $x_{i,t,a}\ge 0$ | Metros de la cohorte $i$ con edad $a$ en servicio en el año $t$. | NB03 14.018 |
| $y_{i,t,a}\ge 0$ | Metros de la cohorte $i$ con edad $a$ que se reemplazan en el año $t$. | NB03 14.019 |

Ambas son continuas. No hay variables binarias.

## 4. Función objetivo

$$
\begin{align}
\min_{x,y}\; Z \;=\; \sum_{t\in\mathcal{T}} \delta_t \Big[
\underbrace{\sum_{i\in\mathcal{I}}\sum_{a\in\mathcal{A}} \lambda_{i,a}\,x_{i,t,a}\,c^{F}_{i}}_{\text{OPEX}_t}
+ \underbrace{\sum_{i\in\mathcal{I}}\sum_{a\in\mathcal{A}} c^{R}_{i}\,y_{i,t,a}}_{\text{CAPEX}_t}
+ \underbrace{\sum_{i\in\mathcal{I}}\sum_{a\in\mathcal{A}} c^{R}_{i}\,\rho_a\,y_{i,t,a}}_{\text{PEN}_t}
\Big]
&& \text{NB03 14.067–14.073} \tag{1}
\end{align}
$$

- $\text{OPEX}_t$: NB03 14.024–14.025, 14.034.
- $\text{CAPEX}_t$: NB03 14.021–14.022, 14.033.
- $\text{PEN}_t$, penalización por vida remanente: NB03 14.027–14.031, 14.035. Encarece reemplazar un tubo joven en la fracción de su vida técnica que aún no ha usado. Un tubo de 75 años o más no tiene penalización.

### ¿Es el costo correctivo un valor esperado?

Sí. Sea $N_{i,t,a}$ el número de fallas del año $t$ en los $x_{i,t,a}$ metros de la cohorte $i$ con edad $a$. El modelo de conteo supone $N\sim\text{BN}(\mu,\theta)$ con $\mu=\lambda_{i,a}\,x_{i,t,a}$, porque la longitud entra como *offset*. Entonces $E[N_{i,t,a}]=\lambda_{i,a}\,x_{i,t,a}$, y con un costo por falla $c^F_i$ fijo:

$$
\begin{align}
E[\text{OPEX}_t] \;=\; \sum_{i}\sum_{a} c^F_i\,E[N_{i,t,a}] \;=\; \sum_{i}\sum_{a} c^F_i\,\lambda_{i,a}\,x_{i,t,a}. \tag{2}
\end{align}
$$

Es exactamente la expresión de NB03 14.025. Es lineal en $x$ porque λ es un parámetro, no una variable. El término no depende de θ: la sobredispersión cambia la varianza del OPEX, no su esperanza. Por eso el LP minimiza el costo esperado y no incorpora riesgo. El costo que se reporta después (NB03 18.036) usa la misma fórmula.

### ¿Están las multas de la SISS?

No. El objetivo tiene solo tres términos: OPEX por fallas, CAPEX y penalización por vida remanente. Ningún parámetro ni expresión del cuaderno representa multas o sanciones. Si $c^F_i$ (columna `Reparar` de `relacion-costos.xlsx`) incluyera multas, sería por cómo se armó esa planilla, que no está en los archivos disponibles.

## 5. Restricciones base (activas en todos los escenarios)

$$
\begin{align}
x_{i,1,a} &= X^0_{i,a} && \forall i\in\mathcal{I},\ a\in\mathcal{A} && \text{NB03 14.037–14.038, 14.061} \tag{3}\\[4pt]
y_{i,t,a} &\le x_{i,t,a} && \forall i,\ t,\ a && \text{NB03 14.040–14.041, 14.062} \tag{4}\\[4pt]
x_{i,t+1,a} &= \big(x_{i,t,a-1}-y_{i,t,a-1}\big)\,\mathbb{1}[a>a_{\min}]
 + \big(x_{i,t,a_{\max}}-y_{i,t,a_{\max}}\big)\,\mathbb{1}[a=a_{\max}] \nonumber\\
&\quad + \mathbb{1}[a=a_{\min}]\sum_{j\in\mathcal{S}(i)}\sum_{a'\in\mathcal{A}} y_{j,t,a'}
&& \forall i,\ a,\ t<H && \text{NB03 14.043–14.059, 14.063} \tag{5}\\[4pt]
x_{i,t,a} &\ge 0,\quad y_{i,t,a}\ge 0 && \forall i,\ t,\ a && \text{NB03 14.018–14.019} \tag{6}
\end{align}
$$

Cómo se lee cada una:

- **(3) Condición inicial.** La red del año 1 es la red actual por edad.
- **(4) No se reemplaza más de lo que existe.** Es la única cota superior de $y$.
- **(5) Balance de envejecimiento y reposición.**
  - Lo que no se reemplaza envejece un año.
  - La edad $a_{\max}$ es absorbente: lo que llega a ella se queda ahí.
  - Todo lo reemplazado en $t$ entra con edad $a_{\min}=0$ en $t+1$, en la cohorte de destino.
  - Como el reemplazo es metro por metro, la longitud total se conserva: $\sum_{i,a}x_{i,t,a}=\bar L$ para todo $t$. Es una consecuencia del balance, no una restricción aparte.
  - Para $t=H$ no hay balance (14.044–14.045).
- **(6) No negatividad.** Está en el dominio de las variables.

**Cronología implícita.** El OPEX del año $t$ se calcula sobre $x_{i,t,a}$, que incluye los metros que se reemplazan ese mismo año. Un tubo reemplazado en $t$ paga sus fallas de $t$ y aparece como nuevo en $t+1$.

## 6. Restricciones de política (una por escenario)

$$
\begin{align}
\text{fallas\_max:}\quad & \sum_{i}\sum_{a}\lambda_{i,a}\,x_{i,t,a} \le F^{\max} && \forall t && \text{NB03 16.002–16.008} \tag{7}\\[4pt]
\text{edad\_prom:}\quad & \sum_{i}\sum_{a} a\,x_{i,t,a} \le \bar a^{\max}\,\bar L && \forall t && \text{NB03 16.011–16.018} \tag{8}\\[4pt]
\text{km\_min\_}f\text{:}\quad & \sum_{i}\sum_{a} y_{i,t,a} \ge f\,\bar L && \forall t,\ f\in\{0{,}005;\,0{,}010;\,0{,}0133\} && \text{NB03 16.021–16.029} \tag{9}
\end{align}
$$

- **(7) Nivel de servicio.** Las fallas esperadas de cada año no superan un tope. También es un valor esperado.
- **(8) Edad promedio de la red, ponderada por longitud.** Como $\sum_{i,a} x_{i,t,a}=\bar L$, equivale a $\bar a_t\le 42$.
- **(9) Tasa mínima de reposición.** 1,33% corresponde a una vida útil de 75 años.

## 7. Lo que el código no tiene

- **Restricción de presupuesto.** No hay tope al CAPEX anual. El README dice explícitamente que no se incluye «restriccion de presupuesto inicial».
- **Capacidad operativa.** No hay máximo de km reemplazables por año.
- **Multas de la SISS.** No están en el objetivo.
- **Variables enteras.** No hay. El modelo es un LP continuo.
- **Valor terminal.** No hay valor de la red al final del horizonte.
- **Límites duros de edad, suavizado y escenarios combinados.** El cuaderno dice que se eliminaron (NB03 00.004, 15.003).

## 8. Diferencias con la formulación del informe anterior

El informe anterior escribía:

$$\min\ VP(LCC)=\sum_t \frac{CAPEX_t(u_t)+OPEX_t(u_t,\lambda_{c,t})}{(1+r)^t}$$

con restricciones de continuidad, capacidad y balance de inventario.

| | Informe anterior | Código | Qué corregir en el informe |
|---|---|---|---|
| Decisión | $u_t$, agregada por año | $y_{i,t,a}$, metros reemplazados por cohorte, año y edad, más el estado $x_{i,t,a}$ | Escribir las variables por cohorte y edad. |
| Tasa de falla | $\lambda_{c,t}$, por cohorte y año | $\lambda_{i,a}$, por cohorte y **edad**, constante en el tiempo. El tiempo entra a través de la edad de $x$. | Usar $\lambda_{i,a}$. |
| Descuento | $(1+r)^{t}$ | $(1+r)^{t-1}$: el año 1 no se descuenta | Ajustar el exponente o declarar $t=0,\dots,H-1$. |
| Horizonte | 30 años | $H=100$ | Decidir el horizonte; con 30 años conviene un valor terminal (sección 9). |
| Términos del objetivo | CAPEX + OPEX | CAPEX + OPEX + penalización por vida remanente | Agregar el tercer término o justificar su eliminación. |
| Multas SISS | Mencionadas en el proyecto | No están | Agregarlas (propuesta 9.1) o decir que no se modelan. |
| «Continuidad» | Restricción | No hay una restricción con ese nombre. La continuidad de la red está implícita en (3) y (5): la longitud total se conserva. | Explicar que es una consecuencia del balance. |
| «Capacidad» | Restricción | Solo $y\le x$ (4). No hay capacidad operativa ni presupuesto. | Si se quiere capacidad, es la propuesta 9.2. |
| Balance de inventario | Restricción | Sí, (5) | Copiar (5). |
| Nivel de servicio | No explícito | (7), solo en el escenario `fallas_max` | Agregar. |
| Políticas | No explícitas | Un escenario por política (7)–(9), nunca combinadas | Describir los cinco escenarios. |

## 9. Propuestas (no están en el código)

Se separan de la formulación implementada.

**9.1 Multas de la SISS como valor esperado.** Si la multa se asocia a cada falla con un monto esperado $m_i$:

$$E[\text{MULTA}_t]=\sum_i\sum_a m_i\,\lambda_{i,a}\,x_{i,t,a}.$$

Sigue siendo lineal y equivale a reemplazar $c^F_i$ por $c^F_i+m_i$. Si la multa se activa cuando un indicador supera un umbral, se necesita una variable de exceso $s_t\ge\sum_{i,a}\lambda_{i,a}x_{i,t,a}-\bar F$, con $s_t\ge 0$ y costo $m\,s_t$. Sigue siendo un LP, pero aplicado al valor esperado del indicador, no a su distribución.

**9.2 Presupuesto y capacidad.**

$$\sum_{i,a} c^R_i\,y_{i,t,a}\le B_t \qquad\qquad \sum_{i,a} y_{i,t,a}\le K_t$$

La primera es presupuesto en pesos y la segunda capacidad en metros.

**9.3 Horizonte de 30 años con valor terminal.** Para no premiar el no reemplazar en los últimos años, se puede agregar al objetivo $\delta_{H}\sum_{i,a}\phi_{i,a}\,x_{i,H,a}$. Aquí $\phi_{i,a}$ es el valor presente del OPEX futuro de un metro de edad $a$, o el costo de reponerlo.

**9.4 Separar AP y AS.** El código está pensado para una red: un solo $\bar L$ y una sola restricción de política. Con dos redes, las restricciones (7)–(9) deben escribirse por red, o resolverse en dos corridas.

## 10. Ajustes para conectar los insumos de esta memoria

Los insumos de la Fase 5 usan otros nombres y formatos que los del cuaderno. Faltan, además, dos archivos.

| Cuaderno espera | Insumo de esta memoria | Ajuste |
|---|---|---|
| `lambda_age.parquet` (cohorte_id, edad, lambda_per_m) | `lambda_age.csv`, mismas columnas | Leer CSV o convertir a parquet. |
| `edad_inicial.parquet` (columna `long_block`) | `edad_inicial.csv` (columna `long_block_m`) | Renombrar la columna. |
| `longitudes.parquet` (`L_c`) | No existe | $L_i$ = suma de `long_block_m` por cohorte, o `cohortes_info.long_total_m`. |
| `costos.parquet` (`c_falla`, `c_rep_m`) | No existe | Etapa de costos, pendiente. |
| `regla_ids.csv` | No existe | Definir la regla de destino por empresa: asbesto cemento hacia HDPE o PVC de igual diámetro **y de la misma empresa**. |
| Cohorte = material × diámetro (Aguas Andinas) | Cohorte = empresa × material × diámetro (5 empresas) | Las restricciones de política (7)–(9) suman sobre todas las empresas. Si se quieren por empresa, hay que indexarlas por empresa. |
