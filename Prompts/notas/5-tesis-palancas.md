# Notas del prompt de tesis y palancas

Notas del equipo sacadas de `prompts/5 - prompt-fase2-tesis-palancas.md` el 2026-12-01. Ese archivo lleva solo lo que se carga en Foundry; aquí van el contexto, los hallazgos, las decisiones y los pendientes.

## Versión

Versión de empalme del 27-nov: texto de negocio del 27-nov con el contrato técnico de la v1.1 (sintaxis de parámetros, signos, versión, reintento). Ver `EMPALME_APLICADO_2026-11-27.md`.

## Paso B · estado

Corre después de la Function de tesis, con el puente ya calculado. Es corto a propósito: solo hace lo que exige ver los números.

**Estado: no desplegado.** Necesita un agente nuevo en Foundry, la ruta `releer_tesis` en la Function y el bucle en el Logic App (decisión D1). Hasta entonces, un `supera_el_pico` queda como brecha material para que lo revise una persona. Lleva el bloque común de arriba.


## Trazabilidad contra el playbook

Del playbook, sin cambios de fondo: las 3 a 5 palancas del playbook (el plan maestro fija el rango del caso) y las familias obligatorias incluida la de transformación de operaciones · los nombres indicativos en lenguaje del negocio · la regla de no doble conteo · el waterfall con verificación aritmética impresa · el detalle por palanca y las 2 o 3 iniciativas que suman su aporte · los cinco hechos de credibilidad etiquetados por dominio · la clasificación triple de madurez con sus definiciones literales · los dos porcentajes (delta no probado y delta en transformación) · la derivación V-17 por palanca e iniciativa · la disciplina de las palancas de datos e inteligencia artificial (V-25) · las dos sendas por tres casos de la Fase 6, con la senda A sin anestesia · la lectura honesta obligatoria · el plan en una frase de 7a · la regla de oro de la capa adicional (4b) · escribir desde la compañía y no desde el comprador (§2.15, V-26).

Añadido tras calibrar contra la nota de Empresa B (láminas 28 a 33): las palancas fuera del puente, con su efecto sobre deuda, caja o capital de trabajo y fuera del caso base · la verificación de ventas y margen implícitos contra el mejor margen de la serie · las dependencias entre palancas y el riesgo de ejecutarlas en desorden · la línea "de X a Y" por palanca, que es lo único de 7a que sobrevive en fase 2 · el criterio de que una oportunidad sin serie ni contrato es opción y no palanca · los tres casos de senda construidos moviendo la tasa anual, no reabriendo cada palanca.

Añadido por mí, porque el BPMN lo exige y el playbook no lo contempla: la fase de brechas dimensionadas contra un referente, con su jerarquía de cuatro fuentes y el premio máximo teórico · el enlace de cada palanca a una porción declarada de una brecha · la marca `tesis_especulativa` · el tope del mejor año de la serie · las palancas sin fórmula con delta cero · el contraste contra las expectativas de to-be del plan maestro.

Añadido el 26 de noviembre de 2026, tras comparar la corrida del agente con la nota de un humano sobre el mismo activo: la fase de imaginar antes de filtrar, con la lista de candidatas visible · las palancas de mecanismo, dimensionadas con un supuesto explícito en vez de contra una brecha · la capa adicional con llaves de ejercicio, en lugar de descartar las opciones inmaduras · la cascada y los síntomas como punto de partida de las ideas · las brechas separadas por dónde caen (resultado, caja o balance) · las iniciativas con hipótesis, hecho que las soporta e indicador de gestión · la credibilidad honesta por palanca y lo que el plan no sostiene · la condición de verdad y el dato a pedir de cada palanca · las lentes de la guía.

Del playbook pero deliberadamente fuera de fase 2: las jugadas de dueño de 7a como lámina (solo sobrevive el plan en una frase) · la secuencia por tramos de 7b · las capacidades de 7d · la foto al año N de 7e · el impacto en balance de 7c · las sensibilidades de la Fase 8.

## Decisiones tomadas al escribir este prompt

La primera versión de este prompt era buena para el rigor y débil para generar ideas. La corrida del 26 de noviembre lo mostró: el agente encontró cinco brechas, todas contra un nivel propio anterior, y propuso tres palancas que cierran porciones de esas brechas. Ninguna es de transformación y las ideas de canal y de datos que el plan maestro había sembrado se perdieron en el camino. El humano, con la misma data, propuso cuatro palancas que suman más de tres veces lo del agente, entre ellas una de crecimiento sobre un canal ya instalado y una de medición, y dejó Venezuela como capa adicional con sus condiciones. Las decisiones de abajo salen de esa comparación.

| Decisión | Qué implica | Reversible |
|---|---|---|
| **Dos clases de palanca: recuperación y mecanismo** | La versión anterior obligaba a que toda palanca cerrara un porcentaje de una brecha. Eso funciona para los márgenes, que tienen un nivel propio al que volver, y mata el crecimiento, la mezcla y la medición, que no tienen historia. Las de mecanismo se dimensionan con una cuenta explícita y un supuesto etiquetado | No |
| **Imaginar antes de filtrar, con la lista de candidatas en la salida** | Antes el agente solo miraba las brechas y por eso solo encontraba lo que la data ya señalaba. Ahora genera una lista larga desde los síntomas, la investigación, las observaciones del investigador, las expectativas to-be y diez lentes, y la prueba después. El analista ve qué se consideró | Sí |
| **La falta de dato no impide cuantificar** | "Cuantificarla sería inventar el aporte" fue la razón con la que el agente descartó la mezcla de canal. Ahora un parámetro sin dato es un supuesto: se escribe, se justifica y se etiqueta. La ausencia de dato se vuelve el dato a pedir al target | Sí |
| **Capa adicional por defecto, descartar como último recurso** | Una opción inmadura se modela aparte, con llaves de ejercicio y fuera del caso base. El agente había descartado Venezuela sin valor; el humano la dejó cuantificada y condicionada | Sí |
| **La etiqueta NO PROBADA no se evita** | Es la parte del premio que se paga cuando ocurre. Si el agente reduce el plan para esquivar la etiqueta o la marca de especulativa, el sistema lo premia por ser tímido | Sí |
| **Las brechas se separan por dónde caen** | La corrida sumó brechas de caja (días de cartera, conversión a caja) al premio máximo de la métrica ancla, y el porcentaje que captura el puente salió del 24% por una mezcla de peras con manzanas. El premio suma solo lo que cae en el resultado | No |
| **El referente nunca es de un año posterior al año base** | En la corrida, una brecha comparaba el 2024 de hoy contra un mejor nivel de 2025 | No |
| **El tope es sobre el margen implícito, no sobre el nivel** | La versión anterior tenía las dos reglas y la del nivel castiga a cualquier empresa que crece | No |
| **La jerarquía de referentes sigue, pero sin detenerse en el primero** | Que la empresa haya tenido un nivel no es su techo. Si hay un referente externo mejor, se usa | Sí |
| **`aplicado_sobre` queda solo en `base_original`** | La Function no soporta "resultado del paso anterior" y lo marcó como pendiente. Hasta que lo soporte, el doble conteo se evita asignando cada mejora a una sola palanca | Sí |
| **En el reintento no se baja la ambición** | El flujo vuelve a llamar al agente con los pendientes de la Function. Una fórmula inválida se arregla, no se elimina la palanca | No |
| **Continuidad: se declaran la de la Function y la propia** | La Function calculó 25,3% real anual con una ventana que incluye los años de arranque; el agente usó 1,1%. Una senda A en su caso alto de 9,4 contra una senda B media de 4,4 es incoherente y nadie lo advirtió | No |
| **`tesis_especulativa` como marca independiente del estado** | Es un dato para el precio, no una condena. Dice cuánto conviene atar al resultado | No |
| **El cierre de la tesis sale de aquí y pasa a la valoración** | Decidir si el negocio cierra exige precio de entrada y retorno mínimo. Este paso arma el puente; la valoración lo convierte en dinero | No |

## Pendientes que este prompt no resuelve

Resueltos en el empalme del 27-nov (Function 3, `tesis.py` 1.1; detalle en `EMPALME_APLICADO_2026-11-27.md`): la Function acepta `capa_adicional` en lista y `cierra` vacío en las de mecanismo; el premio suma solo `donde_cae = resultado`; `referentes` trae `falla_calidad`, `ventana_incompleta` y `anio_desfasado`; se quitó la advertencia por nivel; `tesis_especulativa` ya no es brecha material; el rango de palancas es [4, 6] en el planificador v1.7; la Function calcula `ventas_por_anio` y `ebitda_por_anio` (D2).

Siguen abiertos:

- **La continuidad de la Function.** `base_tesis.continuidad` calculó 25,3% real anual para una serie que arranca en el año de la puesta en marcha. Hay que decidir con qué ventana se calcula. Mientras tanto, el agente declara su tasa propia y la razón de la diferencia, y `senda_B_ajustada` queda solo como lectura de la Function.
- **El paso B no está en el flujo (D1).** Falta el agente en Foundry, la ruta `releer_tesis` y el bucle del Logic App.
- **Normalización.** El prompt avisa cuando una palanca depende de una partida posiblemente no recurrente, pero no existe un paso que normalice.
- **Moneda real contra nominal.** Las sendas llegan en dólares constantes del año base. La valoración tiene que decidir cómo llevarlas a nominal o comparar contra un retorno mínimo en términos reales.

## Qué tendría que hacer la Function 4 (tesis y palancas)

El prompt ya está escrito contra este reparto. Lo que el agente entrega son decisiones y fórmulas; lo que falta en el repo es quien las evalúe.

| Entrada que recibe del agente | Qué calcula | Campo que llena |
|---|---|---|
| `formula_calculo` + `parametros` + `concepto_base` + `anio_base` de cada palanca | Evalúa la fórmula contra las cifras, igual que `kpi_engine.compilar` | `cuantificacion.delta` |
| `iniciativas[].peso` | Reparte el delta de la palanca | `iniciativas[].aporte` |
| `puente.orden` con `aplicado_sobre` | Suma los deltas, todos sobre el año base, y verifica que cierre | `punto_de_partida`, `punto_de_llegada`, `cierra_aritmeticamente` |
| `ventas_implicitas_anio_n.formula_calculo` | Nivel de ventas y margen implícito, y los compara con el mejor de la serie | `ventas_implicitas_anio_n.valor`, `margen_implicito`, `mejor_margen_de_la_serie` |
| `madurez` de cada palanca | Suma los deltas por clase sobre el delta total, y marca la tesis como especulativa si el delta no probado pasa de la mitad | `pct_delta_no_probado`, `pct_delta_transformacion`, `tesis_especulativa` |
| Margen implícito + mejor margen de la serie | Compara y devuelve "recupera" o "supera_el_pico". En el segundo caso, el flujo pasa al paso B antes de seguir | `puente.veredicto` |
| `tasas_anuales` de cada senda | Proyecta la métrica ancla año por año hasta el año N, por caso | `trayectoria`, `valor_ancla_anio_n` |
| Ventas del año base + ventas implícitas del año N | Ventas año por año: en la senda B, interpolación geométrica entre las ventas del año base y las implícitas del año N; en la senda A, las ventas crecen al mismo ritmo que el ancla, es decir con margen constante. Para los casos bajo y alto se mantiene el margen de cada año del caso medio. La valoración las necesita para proyectar capex, depreciación y capital de trabajo | `ventas_por_anio` |
| `margen_ebitda_por_anio`, solo si el ancla no es EBITDA ni EBIT | EBITDA de cada año = ventas del año × margen declarado | `ebitda_por_anio` |
| `brechas[].tamano` con su fórmula y `donde_cae` | Tamaño de cada brecha. El premio máximo suma solo las que caen en el resultado; las de caja y balance se evalúan aparte, en caja o capital de trabajo | `brechas[].tamano.valor`, `premio_maximo_teorico` |
| `capa_adicional[].cuantificacion` | Evalúa la fórmula igual que la de una palanca fuera del puente. No entra al puente, a las sendas ni al retorno | `capa_adicional[].cuantificacion.delta` |
| `palancas[].cierra[].pct_capturado` | Verifica que entre todas no pasen del 100% de ninguna brecha, y qué porción del premio captura el puente. Una palanca de mecanismo puede traer `cierra` vacío y no es un pendiente | `pct_del_premio_capturado` |

Vale la pena reutilizar el compilador de fórmulas de `kpi_engine`: mismo juego de tokens, mismos operadores, misma alerta de constantes inusuales. Lo único nuevo son los parámetros con nombre, que hoy el motor de KPIs no tiene.

Nada de esta Function toca precio ni retorno: recibe cifras y fórmulas, y entrega el puente y las trayectorias. El despeje del múltiplo de entrada, el múltiplo de capital invertido y el retorno son de la Function de valoración.
