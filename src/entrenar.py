"""Entrena los dos clasificadores con el mismo protocolo y elige uno.

Solo usa data/train.csv. El conjunto de prueba no se abre aquí: la elección del modelo
y el umbral de confianza salen de validación cruzada sobre entrenamiento, para que la
evaluación final (src/evaluar.py) sea una medición honesta y no una que ya influyó.

Uso:  python -m src.entrenar
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import MultinomialNB

from src.preprocesamiento import construir_pipeline

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
MODELOS = RAIZ / "models"

SEMILLA = 42
FALLBACK = "fuera_de_dominio"

# Mismo protocolo para los dos: mismos rasgos, misma validación, misma métrica.
# Solo cambia el clasificador y su hiperparámetro de regularización.
CANDIDATOS = {
    "naive_bayes": (
        MultinomialNB(),
        {"clasificador__alpha": [0.01, 0.05, 0.1, 0.3, 0.5, 1.0]},
    ),
    "regresion_logistica": (
        LogisticRegression(max_iter=5000, random_state=SEMILLA),
        {"clasificador__C": [0.5, 1, 5, 10, 30, 100]},
    ),
}

UMBRALES = np.round(np.arange(0.05, 0.61, 0.01), 2)


def cargar(nombre: str) -> tuple[list[str], list[str]]:
    df = pd.read_csv(DATOS / nombre)
    return df["texto"].tolist(), df["intencion"].tolist()


def validacion() -> StratifiedKFold:
    # Estratificada: cada partición conserva la proporción de intenciones.
    return StratifiedKFold(n_splits=5, shuffle=True, random_state=SEMILLA)


def entrenar_modelo(nombre: str, X: list[str], y: list[str]) -> GridSearchCV:
    clasificador, rejilla = CANDIDATOS[nombre]
    busqueda = GridSearchCV(
        construir_pipeline(clasificador),
        rejilla,
        cv=validacion(),
        scoring="f1_macro",  # macro: todas las intenciones pesan igual
        n_jobs=-1,
    )
    return busqueda.fit(X, y)


def aplicar_umbral(probas: np.ndarray, clases: np.ndarray, umbral: float) -> np.ndarray:
    """La intención más probable, o el fallback si su probabilidad no alcanza el umbral."""
    pred = clases[probas.argmax(axis=1)]
    return np.where(probas.max(axis=1) >= umbral, pred, FALLBACK)


def ajustar_umbral(busqueda: GridSearchCV, X: list[str], y: list[str]) -> tuple[float, list[dict]]:
    """Umbral de confianza elegido con predicciones fuera de partición (nunca con prueba).

    Cada frase de entrenamiento se predice con un modelo que no la vio. Para cada umbral
    candidato, lo que queda por debajo se manda a fuera_de_dominio y se mide el F1 macro.
    El F1 suele ser máximo con el umbral más bajo (nunca decir "no sé"), pero un bot que
    responde cualquier cosa es peor que uno que admite no entender. Por eso se usa la regla
    de una desviación estándar: el umbral MÁS ALTO cuyo F1 queda a no más de una desviación
    estándar (la de la validación cruzada del modelo) del mejor. Gana prudencia sin perder
    más de lo que el modelo ya varía de una partición a otra.
    """
    probas = cross_val_predict(busqueda.best_estimator_, X, y, cv=validacion(), method="predict_proba")
    clases = np.array(sorted(set(y)))
    curva = [{"umbral": float(u), "f1_macro": float(f1_score(y, aplicar_umbral(probas, clases, u), average="macro"))} for u in UMBRALES]
    mejor = max(p["f1_macro"] for p in curva)
    tolerancia = float(busqueda.cv_results_["std_test_score"][busqueda.best_index_])
    elegido = max(p["umbral"] for p in curva if p["f1_macro"] >= mejor - tolerancia)
    return elegido, curva


def main() -> dict:
    X, y = cargar("train.csv")
    MODELOS.mkdir(exist_ok=True)
    resumen = {}
    busquedas = {}
    for nombre in CANDIDATOS:
        busqueda = entrenar_modelo(nombre, X, y)
        busquedas[nombre] = busqueda
        joblib.dump(busqueda.best_estimator_, MODELOS / f"{nombre}.joblib")
        i = busqueda.best_index_
        resumen[nombre] = {
            "mejores_parametros": busqueda.best_params_,
            "f1_macro_cv": float(busqueda.cv_results_["mean_test_score"][i]),
            "f1_macro_cv_desv": float(busqueda.cv_results_["std_test_score"][i]),
        }
        print(f"{nombre}: {busqueda.best_params_}  F1 macro CV = {resumen[nombre]['f1_macro_cv']:.3f} ± {resumen[nombre]['f1_macro_cv_desv']:.3f}")

    # La elección se hace con validación cruzada, no con el conjunto de prueba.
    elegido = max(resumen, key=lambda n: resumen[n]["f1_macro_cv"])
    umbral, curva = ajustar_umbral(busquedas[elegido], X, y)
    config = {"modelo": elegido, "umbral": umbral, "candidatos": resumen, "curva_umbral": curva}
    (MODELOS / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False))
    print(f"Elegido: {elegido}  umbral de confianza = {umbral}")
    return config


if __name__ == "__main__":
    main()
