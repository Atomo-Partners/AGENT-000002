"""El motor de fórmulas (kpi_engine.py, configuracion.py) y config_base/ se editan en la app analisis. Esta app
lleva una copia para poder desplegarse sola. La prueba falla si las dos copias dejan de ser iguales."""
import filecmp
import os

APPS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ANALISIS = os.path.join(APPS, "analisis")
VALORACION = os.path.join(APPS, "valoracion")


def _archivos_de_config(app):
    """Los archivos de config_base/ de una app. fuente/ (las fotos de Notion) solo está en analisis."""
    carpeta = os.path.join(app, "config_base")
    return sorted(n for n in os.listdir(carpeta) if os.path.isfile(os.path.join(carpeta, n)))


def test_la_copia_del_motor_es_igual_a_la_de_analisis():
    assert _archivos_de_config(VALORACION) == _archivos_de_config(ANALISIS), (
        "config_base/ no tiene los mismos archivos en analisis y en valoracion.")
    archivos = ["kpi_engine.py", "configuracion.py"] + [
        os.path.join("config_base", n) for n in _archivos_de_config(ANALISIS)]
    distintos = [a for a in archivos
                 if not filecmp.cmp(os.path.join(ANALISIS, a), os.path.join(VALORACION, a), shallow=False)]
    assert not distintos, f"Difieren entre analisis y valoracion: {distintos}. Copia los de analisis a valoracion."
