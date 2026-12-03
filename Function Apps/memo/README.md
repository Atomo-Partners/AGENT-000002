# App de memo · auditar y dibujar el memo (AGENT-000002 · Fase 2)

El agente de memo escribe las láminas en JSON. Esta app revisa las cifras y arma el HTML. No corrige ni redacta.

## Rutas

| Ruta | Cuándo corre | Qué hace |
|---|---|---|
| `POST /api/auditar` | Después de las tres partes del agente de memo | Revisa cada cifra del memo contra los JSON de origen, las láminas obligatorias, los topes de longitud (título de hasta 110 caracteres, dos líneas) y el estilo, y marca los títulos con términos internos del sistema (`TITULO_CON_JERGA`) y las láminas cuyo cuerpo pasa el presupuesto de caracteres de su tipo (`LAMINA_SOBRECARGADA`; subtítulo hasta 160 y nota de fuente hasta 190). Reporta hallazgos |
| `POST /api/renderizar` | Después de la auditoría | Convierte `memo_largo` y `memo_corto` en HTML con el formato del deck de Atomo. Los gráficos de valoración los dibuja con los datos de la valoración, no con lo que copió el agente. El resumen ejecutivo (`resumen`) va justo después del índice y, con valoración, abre con el valor de empresa en piso, medio y techo, su múltiplo y el patrimonio. La ficha societaria (`ficha`) y la calidad del dato (`calidad`) se dibujan al inicio del anexo. Devuelve también `memo_intermedio_html` ("Resumen ejecutivo"): una selección fija de láminas del memo largo (`INTERMEDIO`), con portada y una lámina de contexto y contenido; es `null` si el memo largo no trae ninguna de esas láminas |

**Cuando el cuerpo de una lámina no cabe.** El HTML lo ajusta en el navegador (también al imprimir a PDF): reduce la escala hasta 80%, pone el gráfico al lado del texto o abre una lámina de continuación con los bloques que sobran, y renumera las páginas y el índice. Por eso el HTML puede tener más láminas que `resumen.laminas`. El cuerpo nunca se pinta sobre la nota de fuente ni el pie; solo un bloque que no se puede partir deja la lámina marcada con `data-desborda`.

Campos mínimos del body: `auditar` pide `memo_largo` y `fuentes`; `renderizar`, `memo_largo`. Si falta alguno responde 400; si la entrada no sirve, 422 con el motivo.

## Archivos

| Archivo | Qué hace |
|---|---|
| `memo.py` | `auditar_memo` |
| `render_memo.py` | `renderizar_memo` |
| `entrada.py` | Lee como objeto lo que el Logic App a veces manda como texto JSON |

No usa `config_base/` ni el motor de fórmulas.

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

`test_render_memo.py` dibuja los gráficos con una valoración real, calculada con las apps `analisis` y `valoracion`. `tests/conftest.py` pone esas carpetas en la ruta.

## Secretos en Key Vault

| Secreto | URL |
|---|---|
| `agt000002-memo-auditar-url` | `https://<app>/api/auditar?code=<clave>` |
| `agt000002-memo-renderizar-url` | `https://<app>/api/renderizar?code=<clave>` |

Hasta el empalme siguen vigentes `func3-auditar-memo-key` y `func3-render-memo-key`, que apuntan a la Function 3.
