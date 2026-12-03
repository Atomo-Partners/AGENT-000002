"""Lectura tolerante de lo que manda el Logic App."""
import json


def como_objeto(valor):
    """Logic Apps a veces manda listas u objetos como texto JSON."""
    if isinstance(valor, str):
        try:
            return json.loads(valor)
        except ValueError:
            return valor
    return valor
