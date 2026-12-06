import pandas as pd

from src.entrenar import DATOS
from src.preprocesamiento import normalizar

train = pd.read_csv(DATOS / "train.csv")
test = pd.read_csv(DATOS / "test.csv")


def test_tamanos_minimos():
    assert len(train) >= 200 and len(test) >= 50
    assert train["intencion"].nunique() >= 10
    assert train["intencion"].value_counts().min() >= 20


def test_sin_duplicados_ni_fugas():
    normal_train = train["texto"].map(normalizar)
    normal_test = test["texto"].map(normalizar)
    assert not normal_train.duplicated().any()
    assert not normal_test.duplicated().any()
    assert not set(normal_train) & set(normal_test), "una frase de prueba está en entrenamiento"


def test_prueba_tiene_las_mismas_intenciones():
    assert set(test["intencion"]) == set(train["intencion"])
