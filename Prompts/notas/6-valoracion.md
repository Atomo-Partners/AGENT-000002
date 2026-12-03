# Notas del prompt de valoración v2.1

Notas del equipo sacadas de `prompts/6 - prompt-fase2-valoracion.md` el 2026-12-01. Ese archivo lleva solo lo que se carga en Foundry; aquí van el contexto, los hallazgos, las decisiones y los pendientes.

## Encabezado

Versión de empalme del 27-nov: el texto de negocio de la v2.0 (21-nov) con el contrato técnico de la Function `calcular_valoracion` (sintaxis de fórmulas, versión, nombres de la entrada, reintento, tasas e impuesto). La v2.0 está en `prompts/Old/prompt_valoracion_v2.0.md`. Los cambios están en "Qué cambió en la v2.1", al final.

**Pasos del flujo:** `Scope_Valoracion` del Logic App. Dos agentes de Foundry (paso A y paso B) con la Function 3 (`calcular_valoracion`) en medio. Cada agente lleva el bloque común más su paso.
**Entrada:** `plan_maestro.seccion_valoracion` y decisiones (paso 16), KPIs calculados (paso 24), tesis y palancas (paso 32), investigación (paso 14), cifras estandarizadas de EMIS (paso 10), parámetros del caso.
**Salida:** `_agente/valoracion_v1.json` (`seleccion` del paso A, `calculo` de la Function y `lectura` del paso B), que consume el memo y hereda la fase 3.
**Origen:** playbook *Nota de inversión ejecutiva v4* — fases 0b.3, 5, 6, 8, 9 y 10, más el Apéndice de fórmulas. Arquitectura del Modelo Base de banca de inversión. Criterio del experto financiero de Atomo (reunión de noviembre de 2026). Revisión técnica externa sobre trampas de EMIS y el bucle agente–Function.
**Fecha:** 21 de noviembre de 2026 (v2.0); 27 de noviembre de 2026 (v2.1).

> **La decisión de fondo.** El riesgo no se castiga en esta etapa, ni por múltiplo ni por tasa: se reporta al lado. Castigar el múltiplo por riesgo país obliga a construir escalas entre calificaciones que nadie puede defender, y un país más riesgoso además suele crecer más rápido. Castigar por rentabilidad es peor: un retorno sobre patrimonio de 3% contra 25% de la industria puede hundir una valoración por una razón que casi nunca es solo rentabilidad. El múltiplo sale de la muestra; la posición dentro del rango se justifica con indicadores de negocio comparables; la calificación de riesgo de cada país viaja al lado como bandera. El costo de capital no aparece en esta fase: exige suponer una estructura de deuda que todavía nadie conoce, y en cualquier fórmula de perpetuidad ese supuesto mueve el valor más que cualquier otra cosa. Llega con el flujo descontado posterior a la diligencia, que es donde se castiga por tasa.

## Cómo está armado

La valoración se hace en tres tiempos, porque el juicio necesita los números y los números necesitan las decisiones:

1. **Paso A, el agente selecciona.** Elige la muestra, ubica el activo en el rango, arma el puente a patrimonio, fija los parámetros de retorno y define los rangos de las sensibilidades. Todo lo que entrega es un insumo computable: nada de resultados.
2. **La Function calcula.** Estadísticos, corredor, patrimonio, flujo del horizonte, retorno, múltiplo máximo de entrada, football field de tres barras, sensibilidad y múltiplos implícitos.
3. **Paso B, el agente lee.** Recibe los números y escribe lo que exige juicio: el veredicto de cierre, la lectura de los chequeos, la variable dominante y las preguntas para la reunión con el dueño.

El paso A nunca escribe un veredicto, y el paso B nunca recalcula un número.

---


## Function de valoración — qué calcula entre el paso A y el paso B

**Guardas de entrada.** Antes de calcular nada, la Function verifica tres cosas y, si alguna falla, devuelve el estado en vez de un número:

| Guarda | Condición | Qué devuelve |
|---|---|---|
| Ancla positiva | La métrica ancla del año base, reexpresada, es mayor que cero | Si no: `ancla_no_positiva`. No calcula corredor, retorno ni despeje; sí calcula el puente y los múltiplos implícitos que no dividan por el ancla |
| Moneda de la tesis | Las sendas de la tesis se toman como índices relativos a su propio año base —ancla del año t sobre ancla del año base, ventas del año t sobre ventas del año base— y se aplican al ancla y a las ventas reexpresadas. Antes, verifica que el año base de la tesis, convertido con la tasa promedio de ese año, coincida con el ancla reexpresada dentro de una tolerancia | Si no coincide: `moneda_tesis_inconsistente`, con las dos cifras. Nunca mezcla monedas en el despeje |
| Serie de EBITDA | Si la métrica ancla no es el EBITDA, la tesis tiene que traer el EBITDA año por año, o la depreciación sobre ventas para reconstruirlo desde el EBIT | Si falta: `flujo_no_determinable`. El corredor se calcula; el retorno y el despeje no |


| Entrada del paso A | Qué calcula | Qué devuelve |
|---|---|---|
| `marco.tasas_emis_por_anio` + cifras | Reexpresa cada año: resultados y flujo a su tasa promedio, balance a su tasa de cierre, en moneda original | Cifras en moneda de valoración |
| Comparables incluidos + `traducciones` | Traduce cada múltiplo a la base del ancla con el margen del comparable; con la estructura del target solo si el comparable no trae margen, y lo marca | Múltiplos traducidos con su regla |
| Muestra de referencia | Mediana, percentiles 25 y 75, mínimo y máximo, y `muestra_suficiente`: falso si hay menos de tres comparables incluidos | `estadisticos` por muestra |
| `corredor.medio` (percentil o subgrupo) | Múltiplo de piso, medio y techo | `corredor` |
| Corredor + ancla | Valor de empresa por escenario | `ev` |
| `puente_a_patrimonio.lineas` | Suma del puente | `patrimonio` por escenario |
| Sendas de la tesis (ancla y ventas por año) + `parametros_retorno` | Flujo de caja libre de cada año: EBITDA − máx(0, EBITDA − depreciación) × tasa estatutaria − capex − ΔKTNO, con ΔKTNO del año t = (ventas del año t − ventas del año t−1) × razón histórica de capital de trabajo sobre ventas, y las ventas del año 0 reales. La razón no lleva piso en cero. Caja acumulada sin rendimiento. Valor de salida = múltiplo de entrada × ancla del año N + caja acumulada. Múltiplo de capital invertido = valor de salida / valor de empresa de entrada. Retorno = múltiplo de capital invertido^(1/N) − 1 | `retorno` por senda y caso |
| `retorno_minimo` con su moneda + diferencial de inflación | Lleva el retorno mínimo a la moneda de valoración | `retorno_minimo_en_moneda_valoracion` |
| Senda B media + horizonte + retorno mínimo | Despeja M = C / (A₀ × K − A_N), con A₀ el ancla de entrada, A_N la de salida, C la caja acumulada y K = (1 + retorno mínimo)^N. Clasifica el resultado por signos antes de devolverlo (ver abajo) | `multiplo_maximo_de_entrada` con estado |
| Estadísticos de las dos muestras + múltiplo máximo de entrada + ancla | Las tres barras: bolsa, transacciones y techo de la tesis. Una muestra vacía omite su barra en vez de fallar; una insuficiente la dibuja marcada como indicativa | `football_field` |
| Patrimonio y valor de empresa del punto medio + cifras | Valor de empresa sobre ventas, sobre EBITDA, sobre EBIT y sobre EBITDA menos capex; patrimonio sobre utilidad neta y sobre patrimonio contable, solo si el patrimonio es positivo; capex sobre EBITDA | `multiplos_implicitos`, con `patrimonio_negativo` si aplica |
| `sensibilidad` en pasos relativos | Grilla centrada en el múltiplo medio del corredor y en el ancla reexpresada. Además, dos reglas de impacto: valor de empresa por cada unidad de ancla, y efecto de cada línea del puente en porcentaje del patrimonio del punto medio | `sensibilidad.celdas`, `sensibilidad.impactos` |
| `partidas_sensibles` | Valor de cada partida en valor de empresa (si afecta el ancla, al múltiplo medio) y en porcentaje del valor de empresa medio, siempre. En porcentaje del patrimonio medio solo si ese patrimonio es positivo y supera el 20% del valor de empresa medio; si no, `null`, porque dividir por un patrimonio pequeño da porcentajes que confunden en la reunión. Conserva la dirección del riesgo que fijó el paso A | `partidas_sensibles` cuantificadas |
| `divergencia_historica.ids` | Divergencia de cada serie contra la mediana y su estabilidad | `divergencia_historica` |
| Resultado final | Conversión a dólares a la tasa única declarada | Cada cifra principal en ambas monedas |

Tres avisos para quien la escriba. Los múltiplos sobre ventas, EBITDA y EBIT se dividen sobre el valor de empresa; solo utilidad neta y patrimonio contable se dividen sobre el patrimonio. El múltiplo de salida se fija por construcción igual al de entrada: no lo dejes configurable, porque es justo la variable que todo el mundo termina moviendo para que el retorno dé.

**El despeje del múltiplo máximo tiene cuatro casos, y hay que clasificarlos antes de devolver un número.** Con D = A₀ × K − A_N:

| Condición | Estado | Qué significa |
|---|---|---|
| D > 0 y C > 0 | `finito` | Hay techo: por encima de M la tesis no rinde. Es el caso normal |
| D > 0 y C ≤ 0 | `inviable` | Ningún múltiplo positivo alcanza el retorno mínimo |
| D ≤ 0 y C ≥ 0 | `sin_techo_finito` | El crecimiento del ancla por sí solo ya supera el retorno mínimo: cualquier múltiplo cumple |
| D < 0 y C < 0 | `piso_por_quema_caja` | La fórmula da un número positivo, pero es un piso y no un techo: al pagar más, la quema de caja pesa menos en proporción. Devolverlo como techo invierte el veredicto |

Si D = 0 y C < 0, el caso es `inviable`. La Function devuelve siempre `{ "estado", "valor" }`, con valor null en `inviable` y `sin_techo_finito`.

---


## Qué cambió en la v2.1 (27-nov, solo ajustes técnicos)

| Cambio | Por qué |
|---|---|
| Fórmulas con `+ - * /` y parámetros `[entre_corchetes]` declarados en `parametros` | Es la sintaxis que evalúa la Function 3 (la misma de la tesis). Un nombre suelto es error de fórmula |
| Nota de signos de EMIS (`purchase_of_ppe` negativo) | Evita razones de inversión negativas |
| Línea VERSIÓN y `version_prompt` en los dos pasos | La traza registra la versión de cada agente |
| Entrada con los nombres reales del Logic App (`base_tesis`, `evaluacion_tesis`, `conceptos_disponibles`) y apartado de reintento | El paso A se repite una vez si la Function no puede computar algo |
| La tasa impositiva estatutaria la pone la Function desde `config/valoracion.json`; el agente deja el campo en null | Decisión del 27-nov: la mantiene Atomo por país, no la decide un agente |
| Las tasas de EMIS las pone la Function desde `cifras.tasas` | El agente las copia; si difieren, la Function usa las de EMIS y avisa |
| La traducción de múltiplos la aplica la Function con los márgenes de `ejes` | La regla es una sola; `formula_calculo` de `traducciones` queda como registro |
| Se quitó "del catálogo de parámetros" de las reglas | El catálogo de parámetros ya no existe (planificador v1.7) |
| `sin_muestra` en los estados de guarda | Si las dos muestras quedan vacías no hay corredor |

## Cómo quedó implementada la Function (`valoracion.py`)

- **Ruta:** `POST /api/calcular_valoracion` en la Function 3. Entrada: `seleccion`, `tesis`, `base_tesis`, `cifras`, `investigacion.mercado_para_valoracion`, `metrica_ancla_plan`, `pais`, `intento`, `max_intentos`.
- **Ancla y año:** la métrica del plan en el año base de la tesis. Si el paso A declara otra métrica es pendiente `CAMBIO_DE_METRICA`.
- **Sendas de la tesis:** llegan en USD constantes del año base. Se aplican como índices al ancla y a las ventas reexpresadas y, por `config/valoracion.json → tratamiento_sendas`, cada año k se multiplica por (1 + inflación de largo plazo del país)^k, para compararlas con el retorno mínimo llevado a moneda local. Sin inflación de los dos países no se convierte nada y se advierte. **Es una decisión revisable.**
- **Pendientes que disparan el reintento:** `MEDIO_NO_COMPUTABLE`, `MUESTRA_DE_REFERENCIA`, `MULTIPLO_NO_COMPUTABLE`, `LINEA_DEL_PUENTE`, `FORMULA_RAZON`, `FORMULA_AJUSTE_KT`, `SENSIBILIDAD_NO_COMPUTABLE`, `CAMBIO_DE_METRICA`. En todos la Function sigue con un respaldo declarado (mediana, fórmula de `formulas_respaldo`, pasos por defecto) para no dejar el flujo sin número.
- **Percentiles:** interpolación lineal, como PERCENTILE.INC de Excel.
- **Retorno:** se calcula entrando al piso, al medio y al techo del corredor (`por_entrada`). `retorno_resumen_entrada_media` es la tabla del memo.
- **Divergencia histórica:** divergencia de cada serie contra la mediana anual de las series elegidas; `persistente`, `reciente` o `erratica`.
- **Pendiente:** las líneas de verificación aritmética de las notas de fuente del memo.

## Qué cambió respecto de la versión anterior y por qué

| Cambio | Origen | Por qué |
|---|---|---|
| Dos pasos con la Function en medio | Revisión técnica | El paso único pedía veredictos sobre números que todavía no existían, y el agente iba a calcular de cabeza o adivinar |
| Punto medio como percentil o subgrupo de ids | Revisión técnica | "Ubicación justificada" no es algo que una Function pueda calcular |
| Valorar en moneda original, convertir al final | Revisión técnica | EMIS mezcla tasa promedio en resultados y de cierre en balance; restar deuda a cierre de un EV a promedio distorsiona el patrimonio |
| Prohibido usar ratios precalculados de EMIS | Revisión técnica | El capital de trabajo de EMIS incluye deuda bancaria de corto plazo y la duplica en el puente |
| Años con ceros falsos fuera de los promedios | Revisión técnica | Sesgan a la baja capex y depreciación |
| Perímetro individual o consolidado, filiales | Revisión técnica | El EBITDA individual no incluye filiales que sí están en el balance |
| Flujo de caja del horizonte acumulado como caja | Revisión técnica | Sin eso se sobrestima el retorno de los negocios intensivos en capex, que es el error peligroso |
| Impuesto con tasa estatutaria sobre el EBIT, con piso en cero | Segunda revisión técnica | La tasa efectiva histórica viene distorsionada, y el impuesto sobre el EBITDA ignora el escudo de la depreciación |
| Ventas año por año desde la tesis | Segunda revisión técnica | Las razones históricas son sobre ventas y la tesis solo entregaba la métrica ancla |
| Cuatro estados en el despeje del múltiplo máximo | Segunda revisión técnica | Con crecimiento alto el despeje puede no tener techo, o devolver un piso disfrazado de techo e invertir el veredicto |
| Tasas de EMIS por año, traducción por base, sensibilidad relativa, ejes en dólares, patrimonio negativo, partidas sensibles cuantificadas | Segunda revisión técnica | Huecos de contrato entre los pasos: el paso A pedía valores que todavía no existían y el paso B tenía que citar impactos sin poder calcularlos |
| Guardas de entrada: ancla no positiva, moneda de la tesis, serie de EBITDA | Tercera revisión técnica | Evitan dividir por cero, mezclar monedas en el despeje y calcular un flujo sin EBITDA |
| Variación del capital de trabajo sobre el crecimiento de ventas, sin piso en cero | Tercera revisión técnica | Calcularla contra el último saldo contable mete un choque artificial en el primer año y duplica el ajuste del puente |
| Capital de trabajo con cuentas hoja | Tercera revisión técnica | El subtotal de cuentas por cobrar de EMIS incluye créditos de impuestos |
| Dirección del riesgo en partidas sensibles, porcentaje sobre valor de empresa siempre y sobre patrimonio solo si es significativo | Tercera revisión técnica | El paso B no puede inferir signos, y dividir por un patrimonio pequeño produce porcentajes absurdos |
| Bandera de muestra insuficiente | Tercera revisión técnica | Estaba en la primera versión y se perdió al reescribir en dos pasos |
| Operación libre de caja y deuda, sin parámetro de apalancamiento | Segunda revisión técnica, con un ajuste propio | Heredar la deuda del target inflaba el retorno de las empresas endeudadas y las apalancaba a costo cero. El revisor proponía permitir apalancamiento con costo de deuda; se fijó en cero para no reabrir la pregunta de estructura que Atomo sacó de esta fase |
| Retorno mínimo con moneda | Revisión técnica | Un 15% sin moneda no significa nada en Colombia |
| Múltiplos implícitos sobre valor de empresa | Revisión técnica | Error de la versión anterior: ventas y EBITDA no se dividen sobre patrimonio |
| Techo y piso según brecha de tamaño | Revisión técnica, matizada | En mid-market, la bolsa suele ser techo y no piso; depende del caso y se declara |
| Chequeo de anclaje del vendedor e intensidad de capex | Revisión técnica | Saber antes de la reunión si el rango queda por debajo del patrimonio contable |
| Preguntas para el dueño | Revisión técnica y experto | Vuelve el resultado accionable en la mesa |
| Football field de tres barras, sin costo de capital | Experto y decisión de Atomo | El costo de capital exige suponer una estructura de deuda desconocida, y en una perpetuidad ese supuesto domina el resultado. Se mueve al flujo descontado posterior a la diligencia |
| Se elimina la verificación por flujo descontado | Revisión técnica | Contradecía la premisa: proyectar con promedios de EMIS producía ruido |
| Perfil de comparables: cuatro ejes obligatorios, el resto opcional | Experto y revisión | Respeta los ejes del experto sin obligar a rellenar lo que la fuente no trae |
| Divergencia histórica solo para bolsa | Experto y revisión | Una transacción es el múltiplo de un día y no tiene serie |

## Pendientes

- **Insumos del investigador.** Las calificaciones por país, la inflación de largo plazo de los dos países, los cuatro ejes de cada comparable y las series de múltiplos de bolsa tienen que estar en su encargo. Ya están agregados a su prompt.
- **Costo de capital.** Sale de esta fase entero y queda para el flujo descontado posterior a la diligencia, junto con la decisión de la estructura objetivo.
- **Normalización.** Sigue siendo el pendiente más caro. El prompt advierte las trampas, pero no hay paso que normalice.
- **La Function.** Implementada el 27-nov en `func-atomo-andino-agt000002-3-kpis-dev/valoracion.py` (22 pruebas). Falta la corrida de control con una valoración real.
- **Tasa impositiva por país.** `config/valoracion.json` trae solo Colombia (35 %), con `estado_revision: pendiente` hasta que Atomo la confirme.
- **Sendas reales contra retorno nominal.** Confirmar con negocio el tratamiento descrito arriba.
