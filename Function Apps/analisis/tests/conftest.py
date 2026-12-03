"""Pone la app en la ruta de importación. El motor (kpi_engine.py, configuracion.py y config_base/) vive
dentro de ella."""
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCTIONS = os.path.dirname(APP)
for carpeta in ("analisis",):
    ruta = os.path.normpath(os.path.join(FUNCTIONS, carpeta))
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
