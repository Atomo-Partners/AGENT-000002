# App de valoración · tesis, valoración y modelo en Excel (AGENT-000002 · Fase 2)

Los agentes deciden y escriben fórmulas; esta app calcula. Nada de lo que sale de aquí lo produce un LLM.

## Rutas

| Ruta | Cuándo corre | Qué hace |
|---|---|---|
| `POST /api/preparar-tesis` | Después del scorecard, antes del agente de tesis | Base de la tesis en la métrica ancla del plan, serie de la ancla, crecimiento de continuidad y referentes por KPI |
| `POST /api/evaluar-tesis` | Después del agente de tesis | Evalúa las fórmulas del agente, valida las reglas del prompt, decide si hay reintento y clasifica la evidencia |
| `POST /api/calcular-valoracion` | Entre el paso A y el paso B de valoración | Corredor de múltiplos, puente a patrimonio, flujo, retorno, múltiplo máximo de entrada, football field y sensibilidad |
| `POST /api/exportar-excel` | Después del paso B | El modelo de valoración en Excel, con fórmulas vivas, en base64. Cuatro hojas: Guía (qué es, cifras clave, glosario y estado de los controles), Supuestos, Valoración y Retornos |

Campos mínimos del body: `preparar-tesis` pide `cifras` y `kpis`; `evaluar-tesis`, `tesis`, `base_tesis` y `cifras`; `calcular-valoracion`, `seleccion`, `tesis`, `base_tesis` y `cifras`; `exportar-excel`, `cifras`, `base_tesis`, `evaluacion_tesis` y `valoracion`. Si falta alguno responde 400; si la lógica rechaza la entrada, 422 con el motivo.

## Archivos

| Archivo | Qué hace |
|---|---|
| `tesis.py` | `preparar_tesis` y `evaluar_tesis` |
| `valoracion.py` | `calcular_valoracion` |
| `excel_modelo.py` | `exportar_excel` |
| `comunes.py` | Lo que comparten los tres: lectura de `config/`, conversión tolerante de lo que escribe el agente y evaluación de una fórmula del agente contra las cifras |
| `config/tesis.json`, `config/valoracion.json` | Configuración propia de la app |

El motor de fórmulas (`kpi_engine.py`), `configuracion.py` y `config_base/` son una copia de los de la app `analisis`, para que esta carpeta se despliegue sola. Se editan en `analisis` y se copian aquí; `tests/test_motor_copia.py` falla si las dos copias difieren.

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

`tests/conftest.py` pone en la ruta la app `analisis`: las pruebas calculan KPIs y scorecard reales para armar la entrada de la tesis. Las cifras de prueba están en `analisis/tests/datos/`.

## Secretos en Key Vault

| Secreto | URL |
|---|---|
| `agt000002-valoracion-preparar-tesis-url` | `https://<app>/api/preparar-tesis?code=<clave>` |
| `agt000002-valoracion-evaluar-tesis-url` | `https://<app>/api/evaluar-tesis?code=<clave>` |
| `agt000002-valoracion-calcular-valoracion-url` | `https://<app>/api/calcular-valoracion?code=<clave>` |
| `agt000002-valoracion-exportar-excel-url` | `https://<app>/api/exportar-excel?code=<clave>` |

Hasta el empalme siguen vigentes `func3-preparar-tesis-key`, `func3-evaluar-tesis-key` y `func3-valoracion-key`, que apuntan a la Function 3. La Function 3 no tiene ruta de Excel.
