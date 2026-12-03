# AGENT-000002 · Fase 2 — Notas del prompt del agente de memo v1.5

**Pasos del flujo:** `Scope_Memo` del Logic App, después de la valoración. Un solo agente de Foundry que se invoca tres veces, una por parte, y la Function 3 (`auditar_memo`) al final.
**Entrada:** las fuentes de la corrida (un objeto con los JSON del flujo), la parte que toca escribir y las láminas ya escritas.
**Salida:** `_agente/memo_largo.json` (partes 1 y 2 unidas), `_agente/memo_corto.json` (parte 3) y `_agente/auditoria_memo.json` (Function).
**Origen:** `prompts/7 - estructura-memo-fase2.md`, que es la decisión de negocio sobre qué lleva cada lámina y cada bloque. Este prompt es su versión ejecutable: mismas reglas, mismo catálogo, más el contrato técnico. Si los dos difieren, manda el 7 y este se corrige.
**Fecha:** 1 de diciembre de 2026. **v1.1:** títulos-insight en las láminas de datos (regla 4, catálogo y revisión) y la tasa de las cifras en USD de la valoración. La v1.0 está en `prompts/Old/prompt_memo_v1.0.md`.

> **Por qué tres invocaciones.** El memo largo tiene entre 57 y 64 láminas. Escrito de una vez no cabe con holgura en una respuesta, y una respuesta cortada no es un JSON. La parte 1 escribe la portada y las secciones 01 a 04; la parte 2, las secciones 05 y 06 y el anexo; la parte 3, el memo corto, con las láminas del largo a la vista para que cada cifra salga idéntica.

> **Renderizado (27-nov).** La Function 3 (`renderizar_memo`, `render_memo.py`) convierte estos JSON en `memo_largo.html` y `memo_corto.html` con el formato del skill `atomo-deck-generator`: láminas de 960×540, paleta azul, portada de montañas, Lora e Inter. El agente no cambia: sigue entregando solo el JSON. Dibuja en SVG los gráficos `barras` y `cascada` que escribe el agente. Los cuatro de la valoración los dibuja la Function directamente desde `valoracion_v1.json`, no desde lo que transcriba el agente: football field en la lámina `football`, recta de múltiplos en `veredicto`, grilla de sensibilidad en `sensibilidad` y mapa de comparables en `muestras`. Basta con que la lámina exista; si el agente puso ahí un bloque `grafico` de ese tipo, se reemplaza. Sin valoración, o si faltan los datos (por ejemplo, márgenes de menos de dos comparables), esos gráficos salen como tabla. El PDF sale imprimiendo el HTML desde el navegador; la conversión automática queda pendiente. Las líneas de "Verificación: {aritmética}" de las notas de fuente las pondrá la Function de render; el agente deja `verificacion` vacío.

---

## Instrucciones del agente

Están en `prompts/8-memo.md` (v1.5, propuesta sin probar; la v1.4, con la que se corrió r3, está en `prompts/Old/8-memo_v1.4.md`). Ese archivo lleva solo las instrucciones y se carga completo en Foundry: las notas, hallazgos y decisiones van aquí.

---

## Qué revisa la Function (`auditar_memo`)

| Código | Qué encontró |
|---|---|
| `ORIGEN_INEXISTENTE` | La ruta de `origen` no existe en las fuentes |
| `CIFRA_NO_COINCIDE` | La cifra escrita no coincide con el valor de la fuente (admite cambio de escala y redondeo a los decimales escritos) |
| `NUMERO_SIN_ORIGEN` | Un número del texto no está en `cifras_usadas`. Exentos: años, enteros hasta 20, fechas, ids de corrida, direcciones y códigos (NIT, RUP, SPF, leyes) |
| `CIFRA_DISTINTA_ENTRE_PARTES` | El mismo origen se escribe distinto en dos láminas, o entre el corto y el largo |
| `TOPE_DE_LONGITUD`, `TITULO_EN_MAYUSCULAS`, `TEXTO_TRUNCADO`, `EMOJI`, `TIPOGRAFIA` | Reglas de forma |
| `REFERENCIA_ROTA`, `ID_REPETIDO`, `SIN_MEMO_CORTO` | Estructura |
| `ESTILO` | Guion largo, palabras y frases prohibidas por la skill writing-style y títulos con forma "tema: remate" (salvo portada, índice, dividers y anexo). Auditoría 1.2 (2026-12-01) |
| `TITULO_CON_JERGA` | El título usa términos internos del sistema (ancla, delta, premio, brecha, corredor, bandera, scorecard…). Auditoría 1.3 (2026-12-03) |
| `LAMINA_SOBRECARGADA` | El cuerpo de la lámina pasa el presupuesto de caracteres de su tipo. Auditoría 1.4 (2026-12-03) |
| `SECCION_FALTANTE` | Falta una lámina obligatoria (portada, índice, dividers, resumen, base, scorecard, puente, lectura_final y las demás que no dependen de la valoración) y no está en `laminas_omitidas`. Auditoría 1.1 (2026-12-01) |

La auditoría no corrige ni detiene el flujo: deja `auditoria_memo.json` con el estado (`sin_hallazgos` o `con_hallazgos`) y la traza lo registra. Decidir si un hallazgo obliga a repetir el agente queda para la ronda del renderizado.

## Decisiones tomadas al escribirlo (revisables)

| # | Decisión | Alternativa |
|---|---|---|
| M1 | Tres invocaciones del mismo agente (largo_1, largo_2, corto) | Una sola, con un tope de salida mayor; o un agente por documento |
| M2 | El agente recibe las fuentes recortadas a lo que usa el memo (sin el catálogo ni las tablas crudas de EMIS) | Mandar todos los archivos completos: más costo por llamada |
| M3 | Origen por identificador (`palancas[P1]`) además de por posición | Solo por posición: más frágil si cambia el orden |
| M4 | Años y enteros hasta 20 no exigen origen | Exigir origen a todo número, como dice la regla 2 del 7: muchos hallazgos por conteos |
| M5 | La auditoría reporta y no reintenta | Reintento automático con los hallazgos, como en la tesis |

## Pendientes

- **Renderizadores** (PDF con Playwright, Word con python-docx) y su QA: siguiente ronda, en una Function aparte.
- **Líneas de verificación aritmética** de las notas de fuente: las producirá la Function de render.
- **`prompts/7`** tiene un bloque duplicado y roto en "Cuántas láminas salen" (una segunda tabla sin encabezado). No se tocó.
- **Calibrar** con la primera corrida real: el tope de salida por parte, el presupuesto de palabras del corto y los exentos de la auditoría.

## Cambios de la v1.2 (2026-12-01)

Pedidos del usuario sobre los comentarios del 01-dic (puntos 3, 4, 6 y 8 de `PROPUESTA_COMENTARIOS_2026-12-01.md`). La v1.1 está en `prompts/Old/prompt_memo_v1.1.md`.

| Punto | Qué cambió en el prompt | De dónde salen los datos |
|---|---|---|
| 3 · ancla explícita | Panel obligatorio "Por qué {ancla}" en la lámina `base`; bloque `ancla` en la sección 01 del corto | `plan_maestro.decisiones.metrica_ancla` (planificador v1.8 agrega `alternativas_descartadas` y `anio_y_por_que`), `scorecard.ancla_distinta` |
| 4 · múltiplos con rangos | Lámina nueva `multiplos` después de `corredor`; bloque `multiplos` en la sección 04 del corto | `valoracion.calculo.tabla_multiplos` (valoración 1.1). La tabla la dibuja el render 1.2 |
| 6 · escritura humana | Sección "Cómo se escribe el texto" adaptada de la skill writing-style (sin la voz de Emilio); regla 4 sin eslóganes ni "tema: remate"; plantillas de título sin dos puntos; revisión final | Auditoría 1.2 marca ESTILO |
| 8 · banderas | `kpis_*` con columna "qué mide"; `banderas` con qué mide, justificación citada, implicación y qué hace la tesis; riesgos del corto con qué mide | `scorecard.filas[].que_mide`, `como_se_calcula`, `justificacion_bandera` (scorecard 2.6) |

Regla 14 nueva: los textos que escribe la Function para citarse se citan con su sentido intacto. La ruta de los pasos de sensibilidad quedó explícita en la lámina `sensibilidad` (errores de origen repetidos en las pruebas del 30-nov).

## Fuentes por parte (2026-12-03, solo en el simulador de la copia)

Cada parte del memo recibe `fuentes` sin las ramas que no usa. La lista está en el simulador local, que no vive en este repositorio (`logic_app.py`, `FUENTES_SIN_USO_EN_MEMO`), y la aplica `Entrada_memo`. Entra en la lista solo lo que ninguna lámina de esa parte declara como fuente en el catálogo y que ninguna de las 8 corridas con Claude citó en esa parte. El auditor sigue recibiendo `fuentes` completo.

| Parte | Ramas que no recibe |
|---|---|
| Las tres | `cifras_emis.calidad.parrafos_sin_clasificar` |
| largo_1 | `plan_maestro.expectativas`; `seleccion_kpis.suficiencia` y `preguntas_para_el_target`; `tesis.candidatas`; de `valoracion.calculo`: `sensibilidad`, `comparables`, `tabla_multiplos`, `football_field`, `multiplos_implicitos`, `divergencia_historica`; de `valoracion.seleccion`: `comparables`, `sensibilidad`, `divergencia_historica`; de `valoracion.lectura`: `coherencia`, `preguntas_para_el_dueno` |
| largo_2 | `cifras_emis.calidad.validaciones`; `seleccion_kpis.suficiencia`; `plan_maestro.seccion_kpis` |
| corto | `cifras_emis.calidad.validaciones`; `seleccion_kpis.suficiencia`; `plan_maestro.expectativas` y `seccion_kpis`; `tesis.candidatas` |

Medido sobre las entradas de las 8 corridas, sin llamar al modelo: la entrada del memo baja 15% (1.312 a 1.111 mil caracteres por corrida), unos US$ 0,41 por corrida en API. Las 7.307 cifras citadas en esas corridas siguen teniendo su rama en las fuentes recortadas de su parte. Ningún modelo ha escrito todavía un memo con las fuentes recortadas.

En la Logic App el equivalente son tres acciones nuevas (una por parte) que quitan esas ramas de `Fuentes_memo` con `removeProperty`/`setProperty`, y `Entrada_memo_1/2/3` leyendo de ellas; `Auditar_memo` sigue leyendo `Fuentes_memo`. No está hecho.

## Títulos v1.4 y recorte de fuentes: resultado de r3 (2026-12-03)

Lote solo-memo sobre empresa_e, empresa_c, empresa_b, empresa_f y empresa_a (US$ 12,25). Detalle en `pruebas/_trabajo/claude/comparacion_titulos_r1_r3.md`.

- Títulos con términos internos: de 9 o 10 por caso a 0. Largo medio de 59 a 100–105 caracteres.
- Entre 2 y 7 títulos por caso pasan el tope de 110 (casi todos por 1 a 7 caracteres) y dos volvieron a la forma "tema: remate".
- Recorte de fuentes: ninguna de las 4.546 cifras citadas apunta a una rama que su parte no recibió; cero `ORIGEN_INEXISTENTE` y cero `CIFRA_NO_COINCIDE`.
- El memo corto sigue entre 2.200 y 3.000 palabras (texto del HTML) contra un presupuesto de 1.400 a 1.600.

## Desborde de las láminas y presupuesto de caracteres (2026-12-03)

**Qué pasaba.** El cuerpo de la lámina no tenía límite propio: cuando no cabía ni al 80%, seguía hacia abajo y se pintaba sobre la nota de fuente y el pie. Medido en el navegador sobre los cinco memos de r3 (sin red, con las fuentes de reemplazo de Lora e Inter): de 8 a 11 láminas de 62 por caso. En los cinco casos: `resumen`, `base`, `muestras`, `corredor` y `sensibilidad` (necesitan entre 1,4 y 2,3 veces el alto disponible). En tres o cuatro: `veredicto`, `ficha`, `credibilidad`, `balance`. El cuerpo dispone de 271 a 303 px de los 540 de la lámina.

**Qué hace el render 1.5** (`Function Apps/memo/render_memo.py`), en el navegador y por lámina:

1. Encabezado más compacto (título de dos líneas a 23 px, subtítulo a lo ancho, menos margen superior).
2. Escala del cuerpo de 100% a 80% en pasos de 5 puntos.
3. Si no cabe, gráfico a la izquierda y el resto a la derecha.
4. Si tampoco, lámina de continuación con el mismo encabezado y "· continuación" en el kicker: pasan los bloques que sobran; las tablas se parten por filas y las listas por ítems. Se renumeran las páginas y el índice.
5. El cuerpo queda recortado a su zona. Solo un bloque que no se puede partir y no cabe solo deja la lámina marcada (`data-desborda`).

**Render 1.6 (mismo día): etiquetas de los gráficos.** Con el cuerpo ya contenido quedaban etiquetas montadas dentro de tres gráficos. En cascada y barras, la etiqueta de cada barra iba en una línea sin límite de ancho: ahora se parte en hasta tres líneas dentro de su columna y el pie del gráfico crece 10 px por línea. En la recta de `veredicto`, piso, medio y techo se escribían a altura fija: cuando dos marcas quedan a menos del ancho de sus rótulos se unen ("Piso y medio"). En el mapa de `muestras`, el nombre de cada burbuja se pone arriba, abajo o a un lado, donde no cruce otro texto ni otra burbuja. El ancho del texto se estima por caracteres, no se mide.

Resultado sobre los cinco memos de r3, redibujados sin llamar a ningún modelo (`pruebas/_trabajo/claude/<caso>/r3/salidas/`, que reemplazan a los HTML del render 1.4; ningún par de textos se cruza en las cinco corridas): cero láminas con desborde; de 5 a 7 láminas de continuación por memo (el largo pasa de 62–63 a 67–69 láminas). Medido con las fuentes de reemplazo: con Lora e Inter el número de continuaciones puede cambiar, pero el mecanismo mide el texto real.

**Presupuesto del cuerpo** (bloques y banner, sin título, subtítulo ni fuente). Sale de lo que hoy cabe al 100%. Está en el prompt 8 v1.5 ("Cuánto cabe en una lámina") y en el auditor 1.4 (`PRESUPUESTO_CUERPO`, hallazgo `LAMINA_SOBRECARGADA`, que solo reporta).

| Tipo de lámina | Caracteres hoy (r3) | Presupuesto |
|---|---|---|
| Con gráfico (propio o de la Function en `football`, `veredicto`, `sensibilidad`, `muestras`) | 300 a 1.700 | 450, sin contar el gráfico |
| Solo tabla | 600 a 2.000 | 1.100; 8 filas; celda de 140 |
| Tarjetas, cifras o lista | 570 a 1.850 | 950; dos tipos de bloque; 3 tarjetas de 160; 3 ítems de 150 |
| `resumen` y `base` | 1.900 a 2.200 | 2.000 (ocupan dos láminas) |
| Subtítulo / nota de fuente | hasta 220 / 405 | 160 / 190 |

Con el prompt v1.4, entre 16 y 20 láminas por memo pasan este presupuesto (las más cargadas: `palancas`, `muestras`, `esperado_vs_encontrado`, `banderas`, `credibilidad`). La v1.5 no se ha probado con ningún modelo: no se sabe si el agente cumple el presupuesto ni si al recortar pierde contenido que importa. El auditor cuenta caracteres; las reglas de filas, tarjetas e ítems solo están en el prompt.

## Memo intermedio (2026-12-03, paso 1 del plan)

`renderizar_memo` devuelve un tercer HTML, `memo_intermedio_html`, titulado "Resumen ejecutivo". Es una selección fija de láminas del memo largo (`INTERMEDIO` en `render_memo.py`), sin texto nuevo del agente: portada, una lámina de contexto y contenido (título y subtítulo de `ficha`, las secciones con su página) y 23 láminas: `resumen`, `base`, `trayectoria`, `crecimiento_real`, `margenes`, `balance`, `kpis_3`, `scorecard`, `firmeza`, `mercado`, `competencia`, `puente`, `credibilidad`, `evaluacion`, `corredor`, `muestras`, `football`, `retorno`, `veredicto`, `sensibilidad`, `riesgos`, `preguntas`, `lectura_final`. Las que el memo largo no trae (sin valoración no hay `corredor`, `football`, `retorno` ni `veredicto`) se saltan y quedan en `resumen.intermedio_sin`.

- Cada lámina cierra su nota de fuente con "Detalle en el memo largo, sección NN (nombre)". No cita el número de lámina porque las continuaciones lo cambian en el navegador.
- Son 25 láminas antes de las continuaciones (30 en Empresa E). Bajar a las 17 del plan exige fundir láminas: una cuarta llamada al agente, que no está hecha.
- `link_memo` no cambia y el memo corto se mantiene.
- En la Logic App falta la acción `Guardar_memo_intermedio_html` y agregar `memo_intermedio_html` al esquema de `Validar_render_memo`. No está hecho.
