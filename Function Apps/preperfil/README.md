# preperfil

Function App de la fase 1 de AGENT-000002: `func-atomo-andino-agt000002-1-dev`. Recibe el texto que Document Intelligence (`prebuilt-layout`, formato markdown) devuelve para los reportes de Supersociedades de una empresa y calcula las cifras del pre-perfil. No usa ningún modelo de lenguaje: todo es determinístico.

| Ruta | Qué hace |
|---|---|
| `POST /api/preperfil/cifras` | Lee las tablas de cada reporte, convierte a pesos y a dólares, calcula EBITDA y márgenes y compara el EBITDA con el piso |

## Archivos

| Archivo | Qué es |
|---|---|
| `function_app.py` | La ruta HTTP y sus respuestas de error |
| `cifras.py` | Toda la lógica (`VERSION` 1.2) |
| `ejemplo_request.json` | Ejemplo de entrada con un reporte de flujo de efectivo (datos anonimizados). No se publica |

## Entrada

```json
{
  "documentos": [{"id": "D1", "nombre": "ResultadoIntegral.pdf", "texto": "<markdown de Document Intelligence>", "estado": "succeeded"}],
  "trm": {"anios": {"2025": {"promedio": 0, "cierre": 0}}},
  "escala_supersociedades": "miles",
  "piso_ebitda_usd": 3000000
}
```

- `documentos` es obligatorio. Un documento con `estado` distinto de `succeeded` o sin texto no se usa y queda en `alertas`.
- `trm` es el contenido de `trm.json`, el archivo que el equipo genera y valida. La Function no consulta la TRM en internet. Sin TRM, ninguna cifra queda en dólares.
- `escala_supersociedades`: `unidades`, `miles` (por defecto), `millones` o `miles_de_millones`.
- De cada reporte solo se usa la columna del año del reporte; el año comparativo se ignora.

## Salida

`version`, `generado`, `nit_documentos`, `escala`, `estados_leidos`, `trm`, `cifras`, `ebitda`, `evaluacion_piso` y `alertas`.

- `cifras`: cada concepto por año, con valor original, pesos, dólares, TRM usada y ubicación (documento, página, renglón).
- `ebitda`: por año, EBIT más depreciación y amortización, con márgenes EBIT y EBITDA. Si falta el flujo de efectivo del año queda `no_determinable`.
- `evaluacion_piso.resultado`: `cumple`, `cumple_parcial`, `no_cumple`, `sin_trm` o `no_determinable`. Basta con que un año con EBITDA calculado cumpla el piso.

Errores: `400` si el cuerpo no es JSON, falta `documentos` o la escala no se reconoce; `500` si ocurre una falla inesperada.

## Configuración

`MARGEN_CERCANO` (variable de entorno, opcional, por defecto `0.10`): qué tan cerca del piso debe estar el mejor año para marcar `cercano_al_piso`.

## Pruebas

No tiene pruebas todavía.
