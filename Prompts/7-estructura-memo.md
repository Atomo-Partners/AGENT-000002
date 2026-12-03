# AGENT-000002 · Fase 2 — Estructura del memo (largo en PDF, corto en Word)

---

## 1. Dos memos, una sola fuente de verdad

| | Memo largo | Memo corto |
|---|---|---|
| Formato | PDF de 960×540, formato Atomo deck | Word, formato Atomo docx |
| Para quién | Socios y analistas que revisan el caso | Socios que deciden si se sigue y se preparan para la reunión |
| Para qué | Soporte completo, auditable lámina por lámina | Decisión y preparación en diez minutos |
| Extensión | Unas 41 láminas de cuerpo más un anexo de 9 a 14 (Empresa B tiene 61) | Tres páginas, una por bloque |

Los dos salen de los mismos JSON y de un mismo paso del agente de memo. Una cifra que aparece en los dos memos es la misma cifra, y el renderizador lo verifica.

### El flujo

1. Termina el paso B de valoración.
2. El agente de memo recibe todos los JSON y escribe `memo_largo.json` (lámina por lámina, con el texto final) y `memo_corto.json`.
3. Una Function de auditoría revisa cada cifra del texto contra los JSON de entrada y cada línea de verificación aritmética.
4. Los renderizadores producen el PDF (HTML a PDF con Playwright) y el Word, que se construye directamente con python-docx desde el JSON, no por conversión de otro `.docx`.
5. La QA automática corre `check_layout.py`, `check_space_balance.py` y `check_pagenumbers.py`, verifica el tamaño de página y compara el texto del JSON contra el texto del PDF.
6. Los dos archivos se guardan en la carpeta del deal.

### Qué produce hoy el flujo

El flujo de la fase 2 llega hasta la tesis y su evaluación, y termina en una compuerta humana: "¿la tesis cierra?". Los pasos de valoración (A y B) y el paso B de la tesis todavía no están en el flujo. Por eso el memo se arma en dos etapas con la misma estructura. El memo de hoy lleva todo hasta la evaluación de la tesis. El memo completo suma la valoración, y las láminas que dependen de ella llevan la marca "(requiere valoración)".

Los archivos que el memo consume hoy son `cifras_emis.json`, `contexto_analisis.json`, `investigacion.json`, `plan_maestro.json`, `seleccion_kpis.json`, `kpis_calculados.json`, `scorecard.json`, `tesis_palancas.json`, `evaluacion_tesis.json` y `traza.json`.

### Reglas del agente de memo

Son la base de su prompt, que es el siguiente entregable.

1. **No calcula.** Toda cifra que escribe sale de un JSON de entrada. Si una cifra no está, no se escribe; se dice que no está.
2. **Cada cifra lleva su origen.** Cada lámina trae una lista `cifras_usadas` con el valor y la ruta del JSON de donde sale. La Function de auditoría rechaza cualquier número del texto que no esté en esa lista.
3. **La misma cifra, idéntica en todas partes.** Lo que dice el resumen reaparece dígito a dígito en la lámina de detalle, en el anexo y en el memo corto. Es la regla que en Empresa B se enuncia como "cada castigo reaparece, dígito a dígito".
4. **Título que se explica solo, de máximo 110 caracteres en dos líneas** (cambio del 2026-12-03; antes, una línea de 64). Se entiende sin ver la lámina: nombra de qué habla, trae su cifra y no usa términos internos (ancla, delta, premio, brecha, senda, corredor, el medio, bandera, scorecard, KPI, compuerta, llaves). El detalle está en la regla 4 de `8-memo.md`. Texto anterior: una sola línea que dice qué significa lo que muestra la lámina para alguien de negocio que no va a leer el cuerpo: la conclusión primero y, si cabe, la cifra que la prueba. Leídos en orden, los títulos cuentan el caso. El dato literal ("qué se ve y en qué unidades") va en el subtítulo. Interpretar no es calcular: el título usa cifras que ya están en los JSON o palabras que se apoyan en ellas (sube, cae, el más bajo de la serie, en rojo, por debajo del corredor), nunca proporciones ni diferencias nuevas. Si el dato no alcanza para concluir, el insight es la duda. Las láminas de las secciones 01 a 06 marcadas con una pregunta en las tablas de abajo llevan título-insight; la portada, el índice, los dividers y el anexo siguen siendo descriptivos. En el deck de Empresa B los títulos tienen una mediana de 60 caracteres y un máximo de 64; el subtítulo llega a 220 y la nota de fuente a 405. Ajuste del 2026-12-01 (skill writing-style): el insight es un enunciado profesional que se puede discutir, no un eslogan ni un aforismo, y no usa la forma "{tema}: {remate}"; las plantillas de título de este documento ya no llevan dos puntos, salvo la portada y el anexo.
5. **Una debilidad sin dato es una queja, no un hallazgo.** Cada bandera trae el indicador, el año, la implicación y, si la Function la cuantificó, su impacto en valor de empresa y en porcentaje del patrimonio.
6. **Nada de estructura del deal.** No hay participación, forma de pago, escrow, plazos ni condiciones de cierre. El plan maestro lo prohíbe y el experto lo ubicó en una fase posterior.
7. **Las palancas se escriben desde la empresa.** "No hay función de datos", nunca "Atomo pone la función de datos". Los juicios sí van en voz de Atomo: "nos gusta", "preguntaríamos".
8. **No recomienda comprar ni descartar.** Reporta el veredicto de cierre y lo que tendría que ser cierto para seguir. La decisión es de una persona.
9. **Lo que no se sabe se dice.** Faltantes, conflictos con EMIS, trampas detectadas y años excluidos aparecen en el memo, no se esconden.
10. **Tipografía.** "Atomo" sin tilde, ningún emoji, ningún título en mayúsculas, decimal con coma y miles con punto (USD 5,45 M · 5,25x · −21,6%).
11. **El scorecard y las banderas se toman como vienen.** Son outputs de sus agentes. El memo no los recalifica ni los reinterpreta: los presenta y los cruza con lo que hace la tesis con cada bandera y, si existe, con el corredor y las preguntas para el dueño.
12. **Nada se trunca con puntos suspensivos.** Un texto que no cabe se reescribe más corto; nunca se corta a media frase. El reporte de la corrida del 26 de noviembre tiene frases cortadas ("calificaciones por debajo de grado de inversión en Fitch y…") y los renderizadores no deben producir eso.
13. **Los números que llegan dentro de textos de las Functions vienen crudos.** Las advertencias de la evaluación traen "59.9 %", "25.33 %" y "4433.2". El agente de memo los reescribe con la convención (59,9%, 25,3%, USD 4,4 M) o no los cita, y la auditoría de cifras revisa que coincidan con el JSON.
14. **Escritura de profesional, no de IA** (2026-12-01, skill writing-style de Atomo). Frases completas con el vocabulario del oficio, empezar por el dato y terminar en el dato o la implicación, sin guiones largos, sin "no es solo X, es Y", sin dos puntos de revelación, sin preámbulos ("cabe destacar"), sin cierres de plantilla ("en resumen") y sin las palabras crucial, robusto, holístico, multifacético, paisaje o apalancar. Sin franqueza anunciada ni frases sabias de cierre. La Function de auditoría marca estas señales como ESTILO; no bloquean.
15. **Los textos de la Function se citan, no se reescriben.** Lo que mide cada indicador y la justificación de su bandera (scorecard) y la justificación de la métrica ancla (plan) se citan con su sentido intacto.

### Cómo se escribe cada lámina

Cada lámina tiene un kicker en minúsculas (el CSS lo pasa a mayúsculas), un título-afirmación, un subtítulo que dice qué se está viendo y en qué unidades, el contenido, un banner de lectura cuando aplica y una nota de fuente. La nota de fuente sigue una plantilla fija: *EMIS Business Report {empresa} ({fecha}) sobre {fuente}, {base}. Cifras en USD a tasa promedio del año ({año}: {tasa}); balance a tasa de cierre ({año}: {tasa}). Verificación: {aritmética}.* La línea de verificación la produce la Function, no el agente, y va en toda lámina que tenga una cifra calculada (35 de las 61 de Empresa B).

---

## 2. Memo largo (PDF)

**Parámetros de formato.** Paleta azul y motivo de portada de montañas, siempre. No se preguntan: están fijos para todos los memos de esta fase.

**Portada.** Título: *{Empresa}: {la frase de una línea}*. Subtítulo: *Nota de inversión · el activo, su trayectoria {año}–{año}, el rango que soporta y las preguntas para el dueño*.

**Índice.** Una fila por sección, con los nombres de las secciones y nunca inventados. Sin íconos.

Los moldes se nombran con el número del catálogo del skill (#1 portada o divider, #4 datos simples, #7 tarjetas, #8 diagrama auto-generado, #9 columnas que calzan en altura, #12 tabla comparativa con banner, #13 tabla simple con panel, #14 filas con cifras, #17 listas numeradas, #20 cierre). Cuando ninguno calza se combinan dos, nunca se inventa uno.

### Sección 01 · La oportunidad

Divider: *Qué hace de {empresa} un activo con valor, dónde está la tensión y sobre qué base contable se construye el rango.*

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `resumen` · #7 + #14 | Insight · ¿por qué mirar esta empresa y qué nos preocupa? {La fortaleza del activo}, pero {la tensión que pesa en el precio} | **Resumen ejecutivo** (2026-12-02): el renderizador lo ubica justo después del índice y dibuja al inicio el valor de empresa en piso, medio y techo, con su múltiplo y el patrimonio, desde `valoracion.calculo`; el subtítulo dice el valor de empresa medio y su múltiplo · Cuatro cifras grandes (ingresos, métrica ancla, margen de la ancla, deuda neta sobre ancla) · la tríada: la fortaleza, la tensión, la pregunta de la que depende la decisión · banner con el mensaje en una frase · banner con el plan en una frase · el veredicto de cierre en una línea | KPIs · `tesis.entrega_a_valoracion.plan_en_una_frase` · valoración B `veredicto` y `lectura_para_decidir_si_seguir` |
| `base` · #13 | Insight · ¿sobre qué cifra se juega el precio y qué tan representativa es? Todo el precio se apoya en {ancla} {año}, {cómo es ese año frente a la serie} | Tabla que baja del estado de resultados hasta el ancla, con una lectura por fila · tres paneles: por qué esa métrica y no la otra, qué línea de resultado se usa para el accionista, por qué ese año y en qué moneda y tasa · la regla: todo múltiplo, retorno y rango se calcula sobre esta cifra · **Panel obligatorio "Por qué {ancla}"** (2026-12-01): la justificación del plan citada, las métricas descartadas con su razón (`alternativas_descartadas`), por qué ese año (`anio_y_por_que`) y, si otra pieza del flujo usó otra ancla, una línea que lo dice | `plan_maestro.decisiones` · valoración A `marco` y `ancla` | · `plan_maestro.decisiones.metrica_ancla` (justificación, alternativas y año) · `scorecard.ancla_distinta`

### Sección 02 · El activo

Divider: *Qué es {empresa} hoy: el portafolio y la trayectoria financiera real.*

Desde el render 1.4 (2026-12-03), `ficha` y `calidad` se escriben en esta sección pero se dibujan al inicio del anexo.

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `portafolio` · #7 | {n} líneas en una sola cadena, de {el insumo} a {el cliente} | Líneas del portafolio con su rol (3 a 6 tarjetas) · canales y modelo · cadena de valor: proveedores, clientes, concentración y dónde captura margen | `investigacion.portafolio`, `canales_modelo`, `cadena_valor` |
| `ficha` · #13 | {Forma societaria} de {año} en {sede}, con USD {activos} M de activos y {x}x de deuda | Ficha verificada (razón social, NIT, constitución, sede, actividad según EMIS, capital registrado, empleados con el año del dato, control) · la industria de catálogo que confirmó el selector, con su confianza, y si es exacta, proxy o fuera de catálogo · perímetro: individual o consolidado, filiales y si están dentro del EBITDA · hasta tres conflictos con EMIS, cada uno con el valor de las dos fuentes | `investigacion.ficha`, `conflictos_con_emis` · `contexto_analisis.industria_catalogo` · `seleccion_kpis.meta` · valoración A `marco.perimetro` |
| `calidad` · #7 | Las cifras son {usables o con reservas} por {la reserva principal} | Seis cajas: años sin datos, fallas de validación (con las reglas que fallan y los años), años parciales (con las cuentas que faltan), cuentas no reportadas (y cuántas son clave), empleados con su año, e inflación y tipo de cambio (el IPC usado y los años en que la tasa se movió más que el umbral). Una línea con el estado de calidad y si hubo bloqueo | `cifras_emis.calidad`, `contexto_analisis.calidad`, `bloqueo`, `movimientos_cambiarios`, `ipc` |
| `trayectoria` · #4 | Insight · ¿el negocio crece y gana rentabilidad, o no? {Qué hizo el negocio en el periodo}, pero {qué pasó con la rentabilidad} | Barras de ingresos y métrica ancla a cinco años, con el margen | KPIs en serie · cifras de EMIS |
| `crecimiento_real` · #4 | Insight · ¿crece de verdad una vez se quita la inflación? {Crece o se encoge} en términos reales, {la cifra del último año} en {año} | Crecimiento nominal contra real, de ingresos y de la ancla, año a año, y contra el sector si hay dato | `kpis.crecimiento_real` · `investigacion.ipc` y `mercado_base.crecimiento` |
| `margenes` · #4 + #14 | Insight · ¿dónde se va o se gana el margen? El margen se {pierde o gana} en {la línea}, {arriba o debajo} del ancla | Cascada de márgenes: bruto, ancla, resultado, año a año, con cada escalón rotulado como fuga arriba o debajo de la métrica ancla. Lo que cae debajo de la ancla, por ejemplo gastos financieros que crecen sin una deuda que los explique, se nombra aquí: es donde el resultado del accionista se separa del operativo. Variante: si el plan maestro eligió ganancia antes de impuestos porque la carga fiscal distorsiona la comparación, se agrega un panel con la tasa efectiva por año | KPIs · `tesis.lectura_del_negocio.cascada` · `plan_maestro.decisiones.linea_de_resultado` |
| `balance` · #13 | Insight · ¿el balance ayuda o estorba a quien compra? {Qué respaldo o qué carga trae el balance} | Balance resumido: activos, activo fijo, intangibles, deuda financiera, patrimonio y su revaluación si la hay · retorno sobre patrimonio abierto en sus componentes · balance siempre a la tasa de cierre | cifras de EMIS · KPIs |
| `kpis_1` a `kpis_3` · #12 | Insight · ¿qué dicen las banderas de este eje? Una frase que nombra el eje y dice qué muestran sus banderas, no la lista de indicadores | Una lámina por eje que fijó el plan maestro (máximo tres): de cuatro a ocho indicadores en serie de cinco años, con valor evaluado, regla de serie, rangos de Atomo, tendencia y bandera (verde, amarilla o roja, con su leyenda). Los indicadores complementarios que pidió el plan no tienen rango y se rotulan "sin rango: se leen por valor y tendencia". El cierre de la sección va como banner de la última lámina · una columna corta "qué mide" por indicador (`scorecard.filas[].que_mide`) | `kpis`, `scorecard.filas` · `plan_maestro.seccion_kpis.ejes` |

### Sección 03 · Por qué nos gusta

Divider: *Gustar es una conclusión de la data: las banderas del scorecard por eje, lo que hace el plan con cada una y qué parte de la lectura se puede verificar.*

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `scorecard` · #12 + #14 | Insight · ¿dónde está sana la empresa y dónde no? {Los ejes en verde} sanos; las alertas están en {los ejes con rojas}. El conteo de banderas va en el subtítulo. Resume dónde se concentran las banderas por eje, sin recalificarlas | Tabla por eje con el conteo de banderas verdes, amarillas, rojas y sin dato · las banderas rojas nombradas, con su valor y su rango · las alertas eliminatorias, si las hay · los puntos ciegos, que son los indicadores que no pudieron evaluarse · si los rangos son de otra industria, el aviso de proxy · una línea que dice que las banderas multiplican el puntaje y no descartan el deal por sí solas | `scorecard.conteo_banderas`, `conteo_por_eje`, `banderas_rojas`, `alertas_eliminatorias`, `puntos_ciegos`, `industria_proxy` |
| `banderas` · #9 | {n} banderas rojas y qué hace el plan con cada una | Hasta cinco columnas, una por bandera roja o alerta eliminatoria, cada una con: qué mide el indicador (`que_mide`, en una frase), por qué está en rojo (`justificacion_bandera` de la Function, citada: valor, ventana, corte que cruza, dirección y tendencia), qué implica para el negocio en una línea, y qué hace con ella la tesis: la cierra una palanca, cae fuera del puente o no está atendida. Las no atendidas aparecen como tales | `scorecard.banderas_rojas`, `alertas_eliminatorias`, `filas` · `evaluacion_tesis.evaluacion.brechas_materiales` · `tesis.palancas[].cierra`. El impacto en valor de empresa, si lo calculó la valoración, viene de valoración A `partidas_sensibles` |
| `firmeza` · #9 | Qué es dato, qué es plan y qué no se puede verificar | Tres columnas. Lo que existe hoy y se sostiene en el dato. Lo que solo existe si se ejecuta: palancas no probadas y su porcentaje del delta. Lo que no se puede verificar con lo que hay: faltantes, líneas no determinables, normalización pendiente, años excluidos por ceros falsos, muestras insuficientes y trampas de EMIS detectadas. Y lo que dicen los controles del flujo: el estado de calidad de las cifras y sus fallas de validación, los indicadores con ventana incompleta, los rangos de otra industria, un ancla de un año anterior al último reportado, las fórmulas del catálogo pendientes de revisión y los reintentos de la tesis | `investigacion.faltantes` · `cifras_emis.calidad` · `scorecard.puntos_ciegos`, `industria_proxy`, `ancla_distinta` · `traza.versiones` · valoración A `no_determinables`, `ancla.trampas_emis_detectadas` · `tesis.madurez_agregada` |

### Sección 04 · El mercado

Divider: *La demanda que sostiene el caso, el vecindario en el que {empresa} compite y el entorno que puede moverla.*

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `mercado` · #4 | Insight · ¿el mercado empuja o frena el caso? {El mercado} {empuja, acompaña o frena} a {empresa}: {el dato que lo muestra}. Sin cifra creíble, la duda | Tamaño, serie, crecimiento, drivers y encaje de la empresa · si existe mercado táctico va como panel, y si es null no hay panel · si no hay cifra de mercado creíble, la lámina se reduce a los drivers y dice "no hay cifra de mercado creíble" | `investigacion.mercado_base`, `mercado_tactico` |
| `competencia` · #4 | {Empresa} rinde como {posición}, no como {la otra} | Competidores nombrados, tamaño relativo, ejes reales de competencia, y un ranking contra los pares si hay dato | `investigacion.panorama_competitivo` |
| `entorno` · #6 (condicional) | {El hallazgo principal de regulación o riesgo país} | Regulación y riesgo país con fuente · hasta cuatro noticias recientes, cada una con su implicación · estructura accionaria si es pública · las observaciones sin cuantificar, marcadas como tales y sin cifra. Aparece si hay al menos dos hallazgos de confianza media o alta | `investigacion.riesgo_pais`, `noticias`, `estructura_accionaria`, `observaciones_sin_cuantificar` |

### Sección 05 · Tesis y valoración

Divider: *Cuánto vale mejorar la empresa, a qué se parece en el mercado, cuánto soporta el precio y si la tesis cierra.*

La sección va en dos bloques: la tesis (qué se podría mejorar y cuánto vale) y la valoración (cuánto cuesta y si el negocio cierra). El orden importa porque el veredicto de cierre usa las sendas de la tesis.

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `brecha` · #4 + #14 | Insight · ¿cuánto del potencial captura el plan? El plan captura {z}% del premio; {de dónde viene o qué deja} | Una barra por brecha dimensionada: nivel de hoy, referente (con su tipo y fuente), tamaño en la métrica ancla y porcentaje que capturan las palancas · la suma es el premio máximo teórico · al pie, los indicadores sin referente | `tesis.brechas`, `premio_maximo_teorico`, `palancas[].cierra` |
| `palancas` · #7 o #17 | {n} palancas, cada una un de X a Y en el lenguaje del negocio | De cuatro a seis tarjetas: nombre, el de X a Y, clase (de recuperación o de mecanismo), madurez (probada, recuperación o transformación), aporte, y credibilidad (creíble, a medias o todavía no) · el elemento de la empresa sobre el que actúa: una marca, un canal, una línea · al pie, las candidatas descartadas con su razón | `tesis.palancas`, `candidatas`, `opciones_descartadas` |
| `puente` · #8 | El plan lleva el {ancla} de USD {x} M a USD {y} M con {n} palancas | Cascada del ancla real al ancla del año N, en el caso medio, con la etiqueta de madurez bajo cada barra · banner: margen implícito contra el mejor margen de la serie (recupera, supera o recortado), ventas implícitas, porcentaje no probado y porcentaje en transformación | `tesis.puente`, `madurez_agregada` |
| `puente_detalle` · #12 | Insight · ¿de qué depende el plan? El plan depende de {la palanca o el supuesto dominante} | Tabla: palanca, mecánica en lenguaje llano, supuesto clave, aporte, y de qué depende y qué pasa si se ejecuta antes de tiempo | `tesis.palancas` (fórmula, supuestos, `depende_de`, `riesgo_si_se_hace_antes`) |
| `credibilidad` · #17 | El plan recupera niveles que la compañía ya mostró | Cinco hechos ocurridos, cada uno con su dominio y su fuente · lo que el plan no sostiene: qué palancas no tienen todavía un hecho que las respalde · una frase · panel condicional con las palancas fuera del puente y su efecto sobre deuda neta, caja o capital de trabajo, siempre fuera del caso base; si no hay ninguna, una línea que lo dice | `tesis.credibilidad`, `lo_que_no_sostiene`, `palancas_fuera_del_puente`, `efecto_fuera_del_caso_base` |
| `capa_adicional` · #7 (condicional) | {La opción} suma {x} solo si se abren {n} llaves a la vez | Una tarjeta por opción inmadura: el de X a Y, por qué no es palanca, las llaves de ejercicio, su aporte y su supuesto. Siempre rotulada "fuera del caso base: ninguna cifra entra al corredor, la TIR base ni la oferta". Si `capa_adicional` está vacía, la lámina no existe | `tesis.capa_adicional` |
| `evaluacion` · #13 | La tesis es {sólida, especulativa o insuficiente} y {el porcentaje no probado} no está probado | Tres cifras: los intentos usados, el nivel de evidencia y el porcentaje del delta no probado · las brechas materiales (pendientes sin resolver, banderas no atendidas, picos superados, senda A que cae, inversión) · las advertencias para la valoración y las conceptuales. Se lee como información para el precio y no como un defecto del plan | `evaluacion_tesis.evaluacion`, `traza.tesis` |
| `muestras` · #8 (requiere valoración) | {Empresa} se parece a {los comparables} en {los ejes} | Mapa de posicionamiento (burbujas por ventas, capitalización, margen y apalancamiento, con el target marcado) · tabla de comparables incluidos y excluidos con motivo, múltiplo, base, calidad de fuente y calificación del país · cuál muestra es techo y cuál piso, y por qué · el universo usado (Latam o emergentes). El riesgo país va al lado, sin castigo | valoración A `comparables`, `riesgo_reportado` · valoración B `lecturas` |
| `corredor` · #13 (requiere valoración) | Insight · ¿qué dice el mercado que vale? El mercado valora el patrimonio entre {a} y {b}; {qué lo mueve más}. El corredor de múltiplos va en el subtítulo | Tres tarjetas (piso en el percentil 25, medio, techo en el 75) con múltiplo, valor de empresa y patrimonio · el puente a patrimonio línea por línea, con las no determinables marcadas · cómo se ubicó el medio, por percentil o por subgrupo de comparables, y por qué · el punto sugerido para una oferta | valoración A `corredor`, `puente_a_patrimonio` · cálculo de la Function |
| `multiplos` · #12 (requiere valoración) | Insight · ¿el precio se ve caro o barato según qué múltiplo se mire? {Dónde cae el medio frente a la muestra en el ancla} y {qué dice el múltiplo que más se aparta} | Tabla que dibuja la Function (2026-12-01): piso, medio y techo del target en EV/ventas, EV/EBITDA, EV/EBIT, patrimonio sobre utilidad y sobre libros, frente a p25, mediana y p75 de bolsa y transacciones en su base original. Marca la fila del ancla, los múltiplos sin comparables, las muestras indicativas (n menor que el mínimo) y los no significativos. El agente escribe título, subtítulo y banner de lectura | Function: `tabla_multiplos` |
| `football` · #8 (requiere valoración) | Tres lecturas de mercado que {se solapan o no} en {dónde} | Football field de tres barras: comparables de bolsa, transacciones y el techo que fija la tesis. Una muestra vacía omite su barra y una con menos de tres comparables se dibuja marcada como indicativa | Function: `football_field` |
| `retorno` · #12 + #14 (requiere valoración) | Insight · ¿el plan es lo que hace funcionar el retorno? Sin plan {pasa o no pasa} el mínimo; con el plan, {y}% | Dos tablas, senda A y senda B, por caso bajo, medio y alto: ancla de salida, caja acumulada, valor de salida, MOIC y TIR · cuatro cifras grandes · al pie los supuestos: operación libre de caja y deuda, salida al mismo múltiplo de entrada, retorno mínimo con su moneda | Function: `retorno` · `tesis.sendas` |
| `veredicto` · #13 (requiere valoración) | {La tesis alcanza el retorno mínimo con holgura, entrando abajo, o no lo alcanza} | El múltiplo máximo de entrada contra el corredor, en una recta con piso, medio y techo · el estado del despeje y cómo se lee (finito, sin techo finito, inviable, piso por quema de caja) · la marca de tesis especulativa si aplica. No es la compuerta de la sección 06: esta lámina responde si la tesis alcanza el retorno al precio del corredor | valoración B `veredicto` · Function: `multiplo_maximo_de_entrada` |
| `sensibilidad` · #12 (requiere valoración) | {La variable dominante} mueve el patrimonio más que el múltiplo | Grilla de múltiplo de entrada contra nivel de la métrica ancla, con la celda base marcada · la variable dominante y cómo se verifica primero en diligencia · una línea con la divergencia histórica de los comparables de bolsa, si se hizo | Function: `sensibilidad` · valoración B `variable_dominante`, `lecturas` |
| `coherencia` · #7 (requiere valoración) | Insight · ¿el vendedor se sentiría bien pagado? Para el vendedor, el medio está {por encima o por debajo} de libros: {x}x | Múltiplos implícitos sobre valor de empresa (ventas, ancla, EBIT, EBITDA menos capex) y sobre patrimonio (utilidad neta y valor en libros) contra la muestra · intensidad de capex · el anclaje del vendedor: qué patrimonio recibe, cuántas veces su utilidad y contra su valor en libros. Si el patrimonio es negativo, sin múltiplos sobre patrimonio | valoración B `coherencia` · Function: `multiplos_implicitos` |

### Sección 06 · La reunión con el target

Divider: *Qué esperábamos y qué encontramos, qué hay que preguntarle al target y qué hace falta para cerrar la lectura.*

Esta sección reemplaza la sección 06 de Empresa B. Allá se cerraba el trato; aquí se prepara la primera conversación.

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `esperado_vs_encontrado` · #12 | De {n} expectativas, {k} se confirmaron y {m} se cayeron | Tabla con las expectativas de as-is y de to-be del plan maestro: qué esperábamos, qué mostró el dato, estado (confirmada, matizada, refutada) y consecuencia. Toda expectativa refutada aparece, sin excepción. Ningún agente emite hoy el estado de las expectativas de as-is: lo juzga el agente de memo con lo que el plan escribió en `como_se_verifica` y `que_la_refutaria` y con los KPIs, y cita las cifras. El destino de las de to-be viene de la tesis | `plan_maestro.expectativas` · `tesis.expectativas_to_be_resueltas`, `expectativas_refutadas` · `kpis` |
| `preguntas` · #12 (requiere valoración) | {n} preguntas para el dueño que mueven el rango | De tres a cinco preguntas de negocio, cada una con qué mueve, su impacto en valor de empresa y en porcentaje del valor de empresa medio, el porcentaje del patrimonio medio solo si la Function lo entregó, y la dirección del riesgo. Si no está cuantificada, dice "no cuantificado" | valoración B `preguntas_para_el_dueno` · Function: `partidas_sensibles` |
| `riesgos` · #12 | Insight · ¿qué puede tumbar el caso? El riesgo dominante es {el riesgo}, porque {por qué pesa}. El número de riesgos va en el subtítulo | Tabla: riesgo, severidad, señal en el dato y qué verificar en diligencia. Sin mitigación contractual: eso es de la fase siguiente | `banderas` · `investigacion.riesgo_pais` · `tesis.madurez_agregada` |
| `informacion` · #6 | Para cerrar la lectura hacen falta {n} datos de la empresa | La solicitud de información, en dos columnas: qué pedir y por qué. Salen de las preguntas para el target del selector, de los faltantes del plan y de la investigación, y del dato que cada palanca dice que habría que pedir. Ordenados por lo que más pesa en la tesis. Es, en la práctica, el borrador de la solicitud de información de la diligencia | `seleccion_kpis.preguntas_para_el_target` · `plan_maestro.faltantes` · `investigacion.faltantes` · `tesis.palancas[].se_verifica_con.dato_a_pedir` · valoración A `no_determinables` |
| `compuerta` · #7 (fondo oscuro) | ¿La tesis cierra? La persona decide: condicionar, corregir o descartar | Lo que encontró la evaluación (nivel de evidencia, brechas materiales, porcentaje no probado) y las tres salidas posibles: condicionar (seguir a la valoración con las brechas como condiciones explícitas), corregir (devolver al paso de tesis a responder las banderas sin atender) o descartar (cerrar el deal con este reporte como entregable). Dice cuál es el siguiente paso del flujo. No elige | `evaluacion_tesis.evaluacion` · diagrama del flujo, compuerta "¿La tesis cierra?" |
| `lectura_final` · #20 | {La condición que decide}, dicha sobre {el activo} | La tríada de lo que la data confirma, advierte y de qué depende la decisión · qué tendría que ser cierto para seguir y qué lo haría inviable · el plan en una frase · una línea de cierre: la data presenta, la decisión es de una persona. Mientras no exista la valoración, la lectura sale de la evaluación de la tesis; con ella, se agrega el estado del cierre | valoración B `lectura_para_decidir_si_seguir` · `evaluacion_tesis.evaluacion` · `tesis.entrega_a_valoracion` |

### Anexo

Divider: *El detalle que sostiene la nota: los múltiplos uno a uno, la justificación de cada palanca, las investigaciones de las banderas, los flujos del retorno y las tasas de cambio.*

| Lámina · molde | Título (tipo; "Insight" = la pregunta que responde y su forma) | Contenido | Viene de |
|---|---|---|---|
| `anexo_comparables` · #12 | {n} transacciones y {m} compañías: los múltiplos de uno en uno | Las dos muestras con múltiplo original, múltiplo traducido a la base del ancla y la regla usada (margen del comparable o estructura del target), fuente y calidad, incluido o excluido y motivo · estadísticos: n, mediana, percentiles 25 y 75, mínimo, máximo y si la muestra es suficiente | `investigacion.comparables`. Los estadísticos, el múltiplo traducido y la regla de traducción vienen de valoración A y de la Function; sin valoración, la lámina muestra las dos muestras tal como las trajo el investigador, con su base y la calidad de la fuente |
| `anexo_divergencia` · #8 (condicional) (requiere valoración) | {Los comparables de bolsa} divergen por {la razón} | Solo si hay al menos un comparable de bolsa con serie de múltiplos de tres o cuatro años: cómo diverge cada uno de la mediana y del target, qué indicador de negocio lo acompaña y si es persistente, reciente o errático | valoración A `divergencia_historica` · Function |
| `anexo_palanca_1` a `_6` · #3 + #13 | Palanca {n} · {nombre}: por qué vale {+x} | Una lámina por palanca: el dato o síntoma que la origina y, si es de recuperación, la brecha y su referente · el mecanismo y el elemento de la empresa sobre el que actúa · la fórmula y los parámetros, con los supuestos y por qué son razonables · las iniciativas, cada una con su hipótesis, el hecho que la soporta y el indicador de gestión · la condición de verdad y con qué dato se verifica · madurez y credibilidad honesta · qué exige y dependencias | `tesis.palancas[n]` |
| `anexo_sintoma_1` a `_3` · #12 | {El síntoma}: {las dos series que no encajan} | Las dos series por año, lado a lado, y la pregunta que abre el síntoma. Debajo, qué candidatas nacieron de él y cuáles llegaron a palanca. Si la cascada encontró una fuga debajo de la ancla, esta es la lámina que la explica | `tesis.lectura_del_negocio.sintomas`, `cascada` · cifras de EMIS |
| `anexo_candidatas` · #12 | {n} ideas consideradas, {k} llegaron al plan | La lista larga: cada candidata con su de X a Y, su clase y su destino (palanca, capa adicional o descartada) y la razón. Permite ver qué se imaginó y por qué se dejó fuera | `tesis.candidatas`, `expectativas_to_be_resueltas` |
| `anexo_seleccion_kpis` · #12 (opcional) | {n} indicadores cubren los ejes del plan; {k} de {m} pruebas de suficiencia no pasan | Cuántos son generales, de la industria y complementarios · las pruebas de suficiencia con su resultado y su detalle completo | `seleccion_kpis.meta.kpis_utilizados`, `suficiencia` |
| `anexo_flujos` · #12 (requiere valoración) | La TIR en flujos: {una entrada, cuatro años, una salida} | Por senda y caso, año por año: ancla, impuesto sobre EBIT, inversión de capital, variación del capital de trabajo, flujo libre, caja acumulada, valor de salida, MOIC y TIR. Operación libre de caja y deuda | Function: `retorno` |
| `anexo_tasas` · #13 | Toda cifra en dólares de esta nota viene de estas tasas | Tasa promedio y de cierre de cada año, moneda de valoración y tasa de conversión final, perímetro, trampas de EMIS aplicadas, años excluidos y los años en que la tasa de cambio se movió más que el umbral de los promedios | valoración A `marco` · `ancla.trampas_emis_detectadas` |
| `anexo_fuentes` · #12 | {n} fuentes, {k} de confianza alta | Fuentes consultadas con tipo, fecha, nivel de confianza y las láminas que sostienen | `investigacion` (todas las fuentes) |
| `anexo_traza` · #13 | Trazabilidad de la corrida | Corrida, fecha, deal, archivo EMIS, versiones de los agentes, del motor y del scorecard, configuración (con las fórmulas pendientes de revisión, si las hay), modelos, intentos de la tesis y tokens | `traza.json` |

### Cuántas láminas salen

Las marcadas "(requiere valoración)" solo existen cuando la valoración esté en el flujo. Hoy el flujo llega hasta la tesis y su evaluación, así que el memo de hoy es la misma estructura sin esas láminas.

| Bloque | Con valoración | Hoy, hasta la tesis |
|---|---|---|
| Portada e índice | 2 | 2 |
| Seis dividers de sección más el del anexo | 7 | 7 |
| Sección 01 | 2 | 2 |
| Sección 02 (con tres láminas de KPIs) | 10 | 10 |
| Sección 03 | 3 | 3 |
| Sección 04 (la tercera es condicional) | 2 a 3 | 2 a 3 |
| Sección 05 (la capa adicional es condicional) | 13 a 14 | 6 a 7 |
| Sección 06 | 6 | 5 |
| Anexo, sin contar su divider | 12 a 17 | 11 a 15 |
| **Total** | **57 a 64** | **48 a 54** |

Lo que se suma frente a la versión anterior sale de lo que el input y output del flujo muestran que ya se produce: la calidad de las cifras, la evaluación de la tesis, la compuerta humana, la capa adicional, los síntomas, la lista de candidatas y la trazabilidad de la corrida. El anexo de selección de KPIs es opcional.

---|---|
| Portada e índice | 2 |
| Seis dividers de sección más el del anexo | 7 |
| Sección 01 | 2 |
| Sección 02 (con tres láminas de KPIs) | 9 |
| Sección 03 | 3 |
| Sección 04 (la tercera es condicional) | 2 a 3 |
| Sección 05 | 12 |
| Sección 06 | 5 |
| Anexo, sin contar su divider (comparables, de tres a cinco palancas, de una a tres banderas, flujos, tasas, fuentes y, si aplica, divergencia) | 8 a 13 |
| **Total** | **50 a 56** |

Son menos que las 61 de Empresa B, pero no tantas menos: lo que sale de la sección 06 (ocho láminas) y de la secuencia del plan (cuatro) se compensa en parte con las láminas nuevas.

---

## 3. Variantes según el estado del flujo y de la valoración

El memo no puede dar por hecho que todo salió bien. La Function y los agentes devuelven estados, y cada uno cambia lo que se muestra. Las mismas variantes gobiernan el memo corto: el bloque que depende de una lámina omitida no sale, y en su lugar va una línea que dice por qué. Por ejemplo, `retorno` y `techo` no salen si el retorno no es determinable, y `vendedor` no lleva múltiplos sobre patrimonio si el patrimonio es negativo.

| Estado | Qué cambia en el memo |
|---|---|
| `ancla_no_positiva` | La sección 05 se reduce a una lámina que explica por qué no se valora por múltiplos. Se omiten `corredor`, `football`, `retorno`, `veredicto`, `sensibilidad` y `coherencia`. El veredicto es "sin veredicto". La reunión se concentra en pasivos y preguntas |
| `moneda_tesis_inconsistente` o `flujo_no_determinable` | No hay `retorno`, `veredicto` ni `anexo_flujos`. El corredor sí se muestra. Se declara en `firmeza` |
| Muestra con menos de tres comparables | `corredor` y `football` se marcan como indicativos, también en el título |
| Muestra vacía | Su barra desaparece del football field. Si las dos están vacías no hay `football` ni `corredor` |
| Despeje `sin_techo_finito` | El veredicto es "cierra con holgura", pero con una advertencia visible: casi siempre significa que la senda B es muy agresiva |
| Despeje `inviable` | "No hay precio que funcione con esta tesis" |
| Despeje `piso_por_quema_caja` | Título: "Depende del múltiplo de salida". Se explica que el retorno mejora al pagar más solo porque se supone salida al mismo múltiplo |
| Patrimonio negativo | `coherencia` sin múltiplos sobre patrimonio, y la reunión empieza por los pasivos, no por el precio |
| `tesis_especulativa` | La marca aparece en `resumen`, `puente`, `veredicto` y `lectura_final` |
| `bloqueo_de_datos_detectado` | Banner en `base` y en `firmeza`, con la base alternativa con la que se trabajó |
| Serie de menos de cuatro años | Aviso en `trayectoria` y en las láminas de KPIs: la trayectoria se lee con debilidad |
| Sin serie de IPC | Se omite `crecimiento_real` y se declara |
| `bloqueo.grave` | No hay memo: el flujo se detiene en la preparación y solo queda la traza. El estado en Notion dice "Bloqueado por datos" |
| `calidad.estado = error` | Banner en `calidad` y en `firmeza` con las reglas que fallan y los años. Los indicadores que dependen de una serie con falla se rotulan, y las brechas que nacen de ellos se presentan con confianza baja |
| `estado_scorecard` = `sin_banderas` o `sin_scorecard` | `scorecard` se reduce a una línea que lo dice y los indicadores de `kpis_*` salen sin bandera |
| `industria_proxy.es_proxy` o `industria_tipo` fuera de catálogo | Banner en `scorecard` y en `kpis_*`: "rangos de otra industria". Si la industria es propia, los indicadores salen sin rango |
| `alertas_eliminatorias` no vacías | Se nombran en `scorecard`, en `banderas` y en `compuerta`, con la advertencia de que el scorecard no descarta por sí solo |
| `evidencia` = `insuficiente` o `especulativa` | El título de `evaluacion` lo dice, y `compuerta` y `lectura_final` repiten la condición |
| Tesis con pendientes tras el reintento | `evaluacion` lista los pendientes sin resolver como brechas materiales |
| Ancla de un año anterior al último reportado (por ejemplo, EBITDA del último año no reportado) | Banner en `base` y en `trayectoria` con el año de la ancla y la razón. La tesis y la valoración se leen desde ese año |
| Fórmulas del catálogo con revisión pendiente | Banner en `firmeza` y en `anexo_traza`: los indicadores se calcularon con fórmulas que todavía no se aprobaron |
| `ancla_distinta` en el scorecard | Banner en `scorecard`: la métrica del plan no es la del catálogo de la industria |

---

## 4. Memo corto (Word)

El memo corto se calca de la nota de Cosméticos Empresa C, que es la que les gustó a los socios, y les gustó por el contenido y por el diseño: las cajas y las tablas resumen. Son tres páginas, cinco secciones numeradas, y en cada bloque un título que ya es una conclusión, cifras en fichas, tablas cortas, una caja de lectura y una nota de fuente al pie. Las secciones siguen el mismo orden del memo largo, con una diferencia: "Por qué nos gusta" no tiene sección propia. Su scorecard va en la ficha del activo y sus banderas en los riesgos de la sección 05.

**Formato.** El de `/atomo-docx-format`: banda azul con logo en la primera página, secciones numeradas en dorado (01, 02…), cuerpo en Calibri 10, títulos en Georgia. El documento no se convierte desde otro `.docx`: se construye directamente desde `memo_corto.json`, como se explica en "Cómo se construyen las cajas en Word".

**Título.** *{Empresa}*. **Subtítulo.** *Oportunidad de inversión · {sector} · {país} · {mes y año}*, igual que en la nota de Empresa C.

**Extensión.** Tres páginas, una por bloque: la 1 lleva las secciones 01 y 02, la 2 la 03 y la 04, la 3 la 05. Entre 1.400 y 1.600 palabras en total, tablas incluidas. La nota de Empresa C tiene 2.060 con un diseño más apretado; en Word las cajas llevan relleno y ocupan más espacio por palabra, y el número se calibra con el primer render.

**Título-insight.** Cada bloque abre con un título de máximo 100 caracteres que ya dice la conclusión para alguien de negocio, con la misma regla del memo largo (regla 4): la conclusión primero, la cifra que la prueba si cabe, sin cifras nuevas. Por ejemplo, "Retorno del capital: ~15% TIR al capturar el margen; el downside está acotado por el precio".

**Nota de fuente.** Cierra cada página con la fuente y, sobre todo, con los límites. En la nota de Empresa C dice que el EBITDA de 2025 no fue reportado al cambiar la fuente. Aquí es donde se declaran los faltantes, los conflictos con EMIS, un ancla de un año anterior al último reportado y la normalización pendiente. Nunca se infiere en silencio.

### Componentes visuales

La nota se apoya en dos familias de componentes, y a los socios les gustaron las dos. El memo corto las conserva.

| Componente | Qué es | Dónde se usa |
|---|---|---|
| Ficha | Caja pequeña con una cifra grande, una etiqueta y una línea de explicación, alineadas en fila de tres o cuatro | Las cuatro cifras de la oportunidad · las cuatro de salud financiera junto a la ficha de la empresa · las tres entradas (baja, media y alta) · las tres cifras del cierre |
| Caja de lectura | Caja de fondo claro con una barra lateral de color. Abre con una negrilla que la nombra | **La brecha, identificada.** · **El plan de creación de valor.** · **Lo que el dueño va a mirar.** · **La raya.** |
| Tarjeta | Caja con una barra superior, un nombre, una etiqueta de rol y una descripción corta, en rejilla de dos o cuatro | Las cuatro líneas del portafolio · los seis riesgos |
| Caja oscura | Caja de fondo azul marino con texto blanco | La sensibilidad del valor · el cierre de la página 3, con tres fichas y la lectura |
| Tabla resumen | Tabla corta, de dos a seis columnas, con la fila final resaltada para el total o el resultado y bandas alternas muy claras | La trayectoria de cinco años · el scorecard · el retorno · el puente de la métrica ancla · del valor de empresa al patrimonio · el techo de entrada · las preguntas para el dueño |

### Cómo se construyen las cajas en Word

El script de `/atomo-docx-format` es un convertidor: lee un `.docx` y descarta lo que no reconoce, incluidos el sombreado y los saltos de página. Eso no impide tener cajas, porque el mismo script ya usa relleno sombreado en sus campos editables y controla los bordes por celda; lo que no hace es exponerlos. Para el memo corto se construye el documento directamente desde `memo_corto.json`, importando las funciones de marca del script (`brand_images`, `new_doc`, `run`, `field`, `add_text`, `cell_fmt`, `bottom_border` y `pagefield`) y extrayendo de `convert()` las dos plantillas de título, la de sección y la de subtítulo, que hoy viven dentro de esa función. Los componentes nuevos son cuatro funciones.

| Función | Cómo se hace |
|---|---|
| `ficha` | Tabla de una fila con una celda por ficha, con relleno claro y separadas por un borde blanco grueso. La cifra va en Georgia grande, la etiqueta en mayúsculas doradas pequeñas y la explicación en gris |
| `caja` | Tabla de una celda con relleno y un borde izquierdo grueso (caja de lectura) o superior (tarjeta). La variante oscura lleva relleno azul marino y texto blanco. Exige que `cell_fmt` acepte borde izquierdo y relleno, que hoy deja fijos |
| `tabla_resumen` | La tabla del formato, con encabezado dorado en mayúsculas y su línea dorada, más bandas alternas y la última fila con relleno claro y negrilla |
| `salto` | Salto de página, que se inserta antes de las secciones 03 y 05 |

Los tintes salen de la paleta del formato: azul marino `0F2035`, dorado `B88E3E` y los grises que el script ya usa. El relleno claro de las cajas y de las bandas es un valor de partida que se afina en el primer render. Las tablas resumen conservan el encabezado dorado del formato Atomo y no el encabezado azul de la nota de Empresa C: la marca manda sobre el color, y lo que les gustó, que son tablas compactas con una fila de resultado resaltada, se conserva.

### Sección 01 · La oportunidad

| Bloque | Título-afirmación (tipo) | Contenido | Viene de |
|---|---|---|---|
| `tesis` | Tesis de inversión: {la fortaleza y la palanca en una frase} | Dos párrafos. El primero, de unas 90 palabras: quién es la empresa, su trayectoria y crecimiento, la fortaleza, la tensión del último ciclo y la brecha que la tesis cierra. El segundo, de unas 80: dónde se ancla la entrada (métrica ancla, año y valor), el corredor de múltiplos de la muestra y su universo, de qué depende el retorno y una frase de cierre · (2026-12-01) unas 70 y 60 palabras, para dejar espacio al bloque `ancla` | `tesis.entrega_a_valoracion.plan_en_una_frase` · valoración B `lectura_para_decidir_si_seguir` · valoración A `ancla`, `corredor`, `comparables` |
| `ancla` | Por qué valoramos sobre {ancla} {año} | Un párrafo de unas 60 palabras: la justificación del plan, la métrica descartada más relevante y su razón, y la limitación del dato si la hay (2026-12-01) | `plan_maestro.decisiones.metrica_ancla` |
| `fichas` | (sin título) | Cuatro fichas, cada una con su cifra y su explicación en una línea. Siempre entran la TIR de la senda B media y una cifra de tensión (deuda neta sobre ancla o crecimiento real); las otras dos son la fortaleza del activo y su margen | Function `retorno` · `kpis` |
| `activo` | El activo: {la frase que lo describe} | Un párrafo de unas 90 palabras y, debajo, cuatro tarjetas del portafolio con nombre, rol y descripción corta, con precios si se divulgan | `investigacion.portafolio`, `canales_modelo`, `cadena_valor` |

### Sección 02 · El activo — ficha y trayectoria financiera

| Bloque | Título-afirmación (tipo) | Contenido | Viene de |
|---|---|---|---|
| `trayectoria` | {El crecimiento y el margen}: la base sobre la que se captura el valor | Tabla resumen de seis filas por cinco años: ingresos, métrica ancla, línea de resultado, margen bruto, margen de la ancla y margen de la línea de resultado. Un año sin dato dice "n.d." y no se estima. La última fila va resaltada. Debajo, una caja de lectura: **La brecha, identificada.**, de unas 60 palabras con dónde está la brecha de rentabilidad, contra qué referente y cuánto vale cerrarla. Si es un nivel propio anterior, se dice el año | `kpis` en serie · cifras de EMIS · `tesis.brechas` (la mayor) y `premio_maximo_teorico` |
| `ficha` | {Razón social} | Los seis campos de la ficha (constitución, sede, control, empleados con el año del dato, actividad y estructura de capital) y cuatro fichas pequeñas de salud financiera tomadas del núcleo de indicadores. Debajo, el scorecard como tabla resumen: una fila por eje con sus banderas verdes, amarillas y rojas, y la lista de las rojas | `investigacion.ficha` · `kpis` · `scorecard.conteo_por_eje`, `banderas_rojas` |

La página 1 cierra con una nota de fuente.

### Sección 03 · El mercado

| Bloque | Título-afirmación (tipo) | Contenido | Viene de |
|---|---|---|---|
| `mercado_base` | {El mercado base}: la base estructural de la tesis | Un párrafo de unas 70 palabras: tamaño, crecimiento, drivers, encaje de la empresa y competidores principales con su eje de competencia. Una tabla resumen con la serie del mercado. Una línea con la calificación de riesgo del país del target y de los países de los comparables, sin castigo. Si no hay cifra de mercado creíble, dice "no hay cifra de mercado creíble" y conserva los drivers | `investigacion.mercado_base`, `panorama_competitivo` · valoración A `riesgo_reportado` |
| `mercado_tactico` (condicional) | {El mercado táctico}: upside fuera del caso base | Un párrafo de unas 60 palabras y una tabla resumen. Declara que no entra en el puente ni en las sendas y las condiciones que tendrían que darse todas a la vez. Si `mercado_tactico` es null, el bloque no existe | `investigacion.mercado_tactico` · `tesis.capa_adicional` |

### Sección 04 · Tesis y valoración

| Bloque | Título-afirmación (tipo) | Contenido | Viene de |
|---|---|---|---|
| `entrada` | Entrada anclada en {la métrica ancla} real: {el corredor} | Un párrafo de unas 60 palabras: la muestra (n, universo, cuál es techo y cuál piso), el ancla, cómo se ubicó el medio y por qué, y el riesgo país al lado, sin descuentos. Tres fichas (entrada baja, media y alta, en los percentiles 25, medio y 75) con múltiplo, valor de empresa y patrimonio | valoración A `comparables`, `corredor`, `puente_a_patrimonio` · Function `corredor` |
| `multiplos` (con valoración) | {Cómo se ve el precio en otros múltiplos} | Tabla resumen de tres filas como máximo: el múltiplo del ancla y los dos que más se aparten o que tengan comparables, con el medio del target y la mediana de la muestra de referencia (2026-12-01) | Function: `tabla_multiplos` |
| `retorno` | Retorno del capital: {la TIR de la senda B media}; {el piso} | Tabla resumen de seis columnas (senda A y B, por caso bajo, medio y alto) con seis filas: crecimiento anual de la ancla, ancla de salida, caja acumulada, valor de salida, MOIC y TIR, esta última resaltada. Debajo, una línea: salida al mismo múltiplo de entrada, operación libre de caja y deuda, retorno mínimo con su moneda. Si el retorno no es determinable, la tabla no sale y se dice por qué | Function `retorno` · `tesis.sendas` |
| `puente` | Puente de {la métrica ancla}: cómo la senda B pasa de {X} a {Y} | Tabla resumen de palanca, de X a Y, aporte y madurez, con una fila final resaltada del ancla de salida · una línea con el porcentaje del premio capturado y el porcentaje no probado · una caja oscura de sensibilidad con el valor de salida y la TIR de cada senda y la variable dominante · una caja de lectura, **El plan de creación de valor.**, de unas 50 palabras con la lectura honesta: cuánto del upside es recuperar lo que el negocio ya tuvo y cuánto es no probado. Las palancas fuera del puente, si las hay, van en una línea, siempre fuera del caso base | `tesis.palancas`, `puente`, `madurez_agregada`, `lectura_honesta` · valoración B `variable_dominante` |

La página 2 cierra con una nota de fuente.

### Sección 05 · La reunión con el dueño

Esta sección ocupa el lugar de "Decisión y ejecución" de la nota de Empresa C.

| Bloque | Título-afirmación (tipo) | Contenido | Viene de |
|---|---|---|---|
| `vendedor` | Qué recibe el vendedor: del valor de empresa al patrimonio | Tabla resumen del puente a patrimonio en el punto medio: valor de empresa, deuda financiera, caja, activos y pasivos no operativos, ajuste de capital de trabajo si está mapeado a un hallazgo, y patrimonio, que va resaltado. Lo que no se puede determinar dice "no determinable". Debajo, la caja de lectura **Lo que el dueño va a mirar.**: patrimonio contra valor en libros y cuántas veces su utilidad. Si el patrimonio es negativo, dice que la conversación empieza por los pasivos | valoración A `puente_a_patrimonio` · valoración B `coherencia` · Function `multiplos_implicitos` |
| `techo` | Techo de entrada: {el múltiplo máximo y su lectura} | Tabla resumen con el ancla de salida de la senda B media, el múltiplo de salida (igual al de entrada), la caja acumulada, el retorno mínimo con su moneda y, resaltado, el múltiplo máximo de entrada con su estado. Debajo, la caja de lectura **La raya.** con el veredicto (cierra con holgura, cierra entrando abajo, no hay precio que funcione, o depende del múltiplo de salida) y la marca de tesis especulativa si aplica | valoración B `veredicto` · Function `multiplo_maximo_de_entrada` |
| `preguntas` | {n} preguntas para el dueño que mueven el rango | Tabla resumen de tres a cinco filas: la pregunta, qué mueve y cuánto (en valor de empresa, en porcentaje del valor de empresa medio, en porcentaje del patrimonio solo si la Function lo entregó, y la dirección del riesgo) y qué dato la resuelve. Lo que no está cuantificado dice "no cuantificado". Mientras no exista la valoración, el bloque es la solicitud de información: qué pedir y por qué | valoración B `preguntas_para_el_dueno` · `seleccion_kpis.preguntas_para_el_target` · `tesis.palancas[].se_verifica_con` · valoración A `no_determinables` |
| `riesgos` | Riesgos: {el dominante} | Hasta seis tarjetas en rejilla de dos columnas, cada una con el riesgo, su señal en el dato y qué verificar. Sin mitigación contractual · cada bandera roja que entre lleva en una frase qué mide (`scorecard.filas[].que_mide`) | `scorecard.banderas_rojas`, `alertas_eliminatorias` · `evaluacion_tesis.evaluacion.brechas_materiales` · `investigacion.riesgo_pais` |
| `lectura` | Lectura para decidir si seguir | Caja oscura de cierre con tres fichas (TIR de la senda B media, MOIC y múltiplo máximo de entrada) y un párrafo: qué tendría que ser cierto para seguir, qué lo haría inviable y el plan en una frase. Termina con lo que decide la persona: condicionar, corregir o descartar. No recomienda | valoración B `lectura_para_decidir_si_seguir` · `evaluacion_tesis.evaluacion` · `tesis.entrega_a_valoracion` |

La página 3 cierra con una nota de fuente.

### Presupuesto de palabras

| Página | Secciones | Palabras |
|---|---|---|
| 1 | 01 y 02 | Unas 550 |
| 2 | 03 y 04 | Unas 500 |
| 3 | 05 | Unas 500 |

Si una página se desborda, se corta en este orden: en la página 1 las cuatro fichas pequeñas de salud financiera, en la 2 la caja oscura de sensibilidad, y en la 3 los dos riesgos de menor severidad.

### Reglas propias del Word

- **Los corchetes solo son campos cuando se piden.** El renderizador escribe el texto con `run` y usa `field` únicamente para los campos deliberados, como `[analista]` y `[fecha de la reunión]`. Así un "[n.d.]" accidental nunca se vuelve un campo editable. De todos modos el agente escribe "n.d." y "no determinable" sin corchetes.
- **Nada se parte entre dos páginas.** Las cajas, las fichas y las filas de las tablas llevan la propiedad de no partirse (`cantSplit`), y cada tabla resumen lleva su título pegado a la primera fila.
- **Los saltos de página son explícitos.** Se insertan con `salto` antes de las secciones 03 y 05, para que cada página lleve su bloque.
- **Las remisiones al memo largo se resuelven por `id`.** El texto dice "ver láminas {corredor}, {retorno}" y el renderizador las reemplaza por el número de página real.
- **El render se verifica en Word y en LibreOffice.** Los bordes parciales y el sombreado de celdas se interpretan distinto en cada uno.
- **No se cambia el contenido al darle formato.** Lo que escribe el agente es lo que sale.

---

## 5. Contratos y renderizado

### Contrato de la lámina del memo largo

Cada lámina del memo largo es un objeto con esta forma. Es lo que el agente de memo escribe y lo que el renderizador consume.

```json
{
  "id": "corredor",
  "seccion": "05",
  "molde": 13,
  "condicional": false,
  "kicker": "Tesis y valoración · valoración de entrada",
  "titulo": "Corredor de 4,5 a 6,0x EBITDA: patrimonio de 10,6 a 18,8",
  "subtitulo": "",
  "bloques": [ { "tipo": "tabla | tarjetas | grafico | lista | cifra", "datos": {} } ],
  "banner": { "etiqueta": "La regla del corredor", "texto": "" },
  "fuente": "",
  "verificacion": [],
  "refs": ["muestras", "retorno"],
  "cifras_usadas": [ { "texto": "5,25x", "origen": "valoracion_A.corredor.medio.multiplo" } ]
}
```

### Contrato del memo corto

```json
{
  "titulo": "",
  "subtitulo": "",
  "secciones": [
    {
      "n": "01",
      "titulo": "La oportunidad",
      "pagina": 1,
      "bloques": [
        {
          "id": "tesis",
          "titulo_afirmacion": "",
          "tipo": "parrafos | tabla_resumen | fichas | caja | tarjetas",
          "contenido": []
        }
      ],
      "nota_de_fuente": ""
    }
  ],
  "refs_al_largo": [ { "bloque": "retorno", "lamina": "retorno" } ],
  "cifras_usadas": [ { "texto": "", "origen": "" } ]
}
```

### Topes de longitud

Calibrados contra el deck de Empresa B.

| Elemento | Tope | Observación |
|---|---|---|
| Título | 110 caracteres | Dos líneas a 26 px (una línea son unos 64) |
| Subtítulo | 220 caracteres | Dos líneas |
| Nota de fuente con verificación | 405 caracteres | Posición fija, a 44 px del borde inferior |
| Filas de tabla | 9 recomendadas, 13 máximo | La mediana del deck es 6. Las únicas que pasan de 13 son balance y KPIs en serie, que son excepciones documentadas |
| Tarjetas por lámina | 3 a 5 | |
| Banderas | 5 | |
| Palancas | 4 a 6 | Es el rango que fija el plan maestro |
| Título-afirmación del memo corto | 100 caracteres | El del memo largo es de 64 porque cabe en una línea de lámina |
| Memo corto | 3 páginas, 1.400 a 1.600 palabras | Se verifica convirtiendo el Word a PDF |

### Gráficos que se generan en código

Todos se construyen en los colores de la paleta elegida, nunca con hexadecimales sueltos, y su script generador se guarda junto al resto (regla del skill).

| Gráfico | Lámina |
|---|---|
| Barras de series | `trayectoria`, `crecimiento_real`, `margenes`, `kpis_*` |
| Cascada (waterfall) | `puente` |
| Football field | `football` |
| Mapa de burbujas | `muestras`, `anexo_divergencia` |
| Grilla con celda base | `sensibilidad` |
| Recta de múltiplos | `veredicto` |

### Verificaciones antes de entregar

Las del skill, ahora automáticas: portada e índice más el número de láminas del JSON, tamaño de 960×540 en cada página, diff de texto entre el JSON y el PDF, `check_layout.py` y `check_space_balance.py` limpios (las portadas, los dividers y el cierre pueden marcar "muy vacía" legítimamente), `check_pagenumbers.py` limpio, ningún título en mayúsculas, ninguna tabla con colores sin leyenda, ningún ícono ni emoji, la nota de fuente en posición fija y pureza de paleta, incluidas las imágenes generadas.

Y las nuevas, propias de este flujo: la auditoría de cifras (cada número del texto está en `cifras_usadas` y su origen existe en los JSON), que cada línea de verificación aritmética sea correcta, que las cifras del memo corto coincidan con las del largo, y que el Word, convertido a PDF, no pase de tres páginas ni deje una sección partida entre dos.
