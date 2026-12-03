"""Pone en la ruta de importación lo que estas pruebas necesitan: la app y las apps vecinas de las que se
toman funciones para armar los datos de prueba."""
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCTIONS = os.path.dirname(APP)
for carpeta in ("analisis", "valoracion", os.path.join("valoracion", "tests"), "memo"):
    ruta = os.path.normpath(os.path.join(FUNCTIONS, carpeta))
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
