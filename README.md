# AGENT-000002 · Perfilamiento de empresas

Código de las Function Apps y prompts de los agentes de AGENT-000002 (Átomo Partners). El agente toma los reportes de Supersociedades y el reporte EMIS de una empresa y entrega el pre-perfil, el memo de inversión y el modelo de valoración en Excel.

## Estructura

```
Function Apps/
  preperfil/     Fase 1. Lee los reportes de Supersociedades y calcula cifras, EBITDA y piso.
  emis/          Fase 2. Lleva el reporte EMIS a cifras estándar.
  analisis/      Fase 2. Industria, KPIs y scorecard. Aquí se edita el motor de fórmulas.
  valoracion/    Fase 2. Tesis, valoración y modelo en Excel.
  memo/          Fase 2. Audita y dibuja el memo.
Prompts/         Un .md por agente de Foundry de la fase 2, agentes.json (qué prompt lleva cada agente) y notas/.
README.md
```

Cada carpeta de `Function Apps/` es una Function App de Azure y se despliega tal cual.

| Carpeta | Function App | Rutas (POST) |
|---|---|---|
| `preperfil` | `func-atomo-andino-agt000002-1-dev` | `/api/preperfil/cifras` |
| `emis` | `func-atomo-andino-agt000002-emis-dev` | `/api/estandarizar` |
| `analisis` | `func-atomo-andino-agt000002-analisis-dev` | `/api/preparar`, `/api/calcular-kpis`, `/api/armar-scorecard` |
| `valoracion` | `func-atomo-andino-agt000002-valoracion-dev` | `/api/preparar-tesis`, `/api/evaluar-tesis`, `/api/calcular-valoracion`, `/api/exportar-excel` |
| `memo` | `func-atomo-andino-agt000002-memo-dev` | `/api/auditar`, `/api/renderizar` |

## Qué no está en este repositorio

- Las Logic Apps que orquestan el flujo. Viven en Azure.
- El simulador local del flujo y sus casos de prueba.
- La skill `atomo-config-fase2`, que genera `config_base/`.
- Los prompts de los agentes de la fase 1.
- Claves, URLs con clave y `local.settings.json`.

## El motor de fórmulas

`kpi_engine.py`, `configuracion.py` y `config_base/` los usan dos apps: `analisis` y `valoracion`. Se editan en `analisis` y se copian tal cual a `valoracion`, para que cada carpeta se despliegue sola. `valoracion/tests/test_motor_copia.py` falla si las dos copias difieren.

`config_base/` la genera la skill `atomo-config-fase2`. No se edita a mano, salvo `industrias.json`. `analisis/config_base/fuente/` guarda la foto de Notion de la que salió.

## Probar

Con Python 3.14 y las dependencias de `requirements-dev.txt` de cada app. Se corre una app a la vez, desde la raíz del repositorio:

```
python -m pytest -q "Function Apps/emis/tests"
python -m pytest -q "Function Apps/analisis/tests"
python -m pytest -q "Function Apps/valoracion/tests"
python -m pytest -q "Function Apps/memo/tests"
```

Las pruebas de `valoracion` y `memo` usan código y datos de las apps vecinas; cada `tests/conftest.py` las pone en la ruta. `preperfil` no tiene pruebas todavía.

### Datos de prueba

Los datos de `tests/datos/`, `emis/ejemplos/` y `preperfil/ejemplo_request.json` están anonimizados. Las empresas se llaman Empresa A, B, C y D. Sus cifras en dinero están multiplicadas por un número entero fijo por empresa, así que las sumas siguen cuadrando; porcentajes, múltiplos, días, tasas de cambio y empleados son los del reporte original. NIT, EMISid, direcciones, teléfonos, correos, fechas de constitución, personas, accionistas y empresas similares son ficticios. Los valores esperados de las pruebas se multiplicaron por el mismo número.

## Desplegar

Cada carpeta se publica sobre su Function App con la extensión de Azure Functions de VS Code (Deploy to Function App, eligiendo la carpeta de la app) o, desde la carpeta, con `func azure functionapp publish <Function App> --python`. El `.funcignore` de cada app deja fuera las pruebas y el README.

Si cambia el motor o `config_base/`, se publican `analisis` y `valoracion`.

Las Logic Apps de la fase 2 no tienen URLs en su código: leen la de cada ruta, con su clave, de un secreto de Key Vault llamado `agt000002-<app>-<ruta>-url`. Cambiar de app o de ruta solo exige actualizar el valor del secreto.

## Reglas del proyecto

- Ningún cálculo se delega a un LLM: los agentes deciden y escriben; las Functions calculan.
- Los `.md` de `Prompts/` solo llevan las instrucciones del agente, que son lo que se carga en Foundry. Las notas del equipo van en `Prompts/notas/`.
- Nada de claves ni de datos de empresas reales en el repositorio.
