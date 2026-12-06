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


def predecir_fuera_de_particion(busqueda: GridSearchCV, X: list[str], y: list[str]) -> np.ndarray:
    """Probabilidades de cada frase de entrenamiento con un modelo que no la vio."""
    return cross_val_predict(busqueda.best_estimator_, X, y, cv=validacion(), method="predict_proba")


# Las intenciones que toman el camino corto. accion_o_dato_propio no: esa siempre va a Encore.
ACCIONES = {
    "accion_reservar_aula",
    "accion_reservar_auditorio",
    "accion_solicitar_computo",
    "accion_solicitar_mantenimiento",
    "accion_solicitar_estacionamiento",
    "accion_abrir_pagina",
    "accion_ver_solicitudes",
    "accion_marcar_avisos",
}
# 0.90 y no 0.95: con 0.95 menos de la mitad de las acciones tomaría el camino corto. Una ruta
# equivocada se corrige sola, porque nada se ejecuta sin «Confirmar»: cuesta un turno, no un trámite.
PRECISION_ACCION = 0.90
UMBRALES_ACCION = np.round(np.arange(0.20, 0.96, 0.05), 2)
# La duda del mismo tema de cada acción. Tomar la acción ante su duda («¿cómo pido un sticker?»)
# abre el mismo formulario que la respuesta habría enlazado, y nada se hace sin confirmar: no
# cuenta como error de ruta. Sí cuenta tomar otra acción u otro servicio.
DUDA_DE_ACCION = {
    "accion_reservar_aula": "reservar_espacio",
    "accion_reservar_auditorio": "reservar_espacio",
    "accion_solicitar_computo": "soporte_computo",
    "accion_solicitar_mantenimiento": "mantenimiento",
    "accion_solicitar_estacionamiento": "estacionamiento",
    "accion_ver_solicitudes": "estado_solicitud",
    "accion_marcar_avisos": "notificaciones",
}


def ajustar_umbral_accion(probas: np.ndarray, y: list[str], minimo: float = 0.0) -> tuple[float, list[dict]]:
    """Confianza mínima para mandar un mensaje por el camino corto de una acción.

    Equivocarse de acción es caro (se arma el trámite equivocado); no tomarla es barato
    (el mensaje sigue al asistente completo). Por eso se busca el umbral MÁS BAJO cuya
    precisión de ruta, fuera de partición, llega a PRECISION_ACCION; si ninguno llega, el más alto.
    Precisión de ruta: de los mensajes que tomarían una acción, cuántos eran esa acción o
    su duda del mismo tema (DUDA_DE_ACCION). Cobertura: de las acciones reales, cuántas toman
    el camino corto con su propia herramienta. `minimo` es el umbral general: por debajo de él
    el diálogo ya contesta «no entendí», así que una acción nunca se toma con menos.
    """
    clases = np.array(sorted(set(y)))
    pred, conf, real = clases[probas.argmax(axis=1)], probas.max(axis=1), np.array(y)
    es_accion = np.isin(pred, list(ACCIONES))
    total = int(np.isin(real, list(ACCIONES)).sum())
    mismo_tema = (pred == real) | (np.array([DUDA_DE_ACCION.get(p) for p in pred]) == real)
    curva = []
    for u in UMBRALES_ACCION:
        tomadas = es_accion & (conf >= u)
        aciertos = int((tomadas & mismo_tema).sum())
        cubiertas = int((tomadas & (pred == real)).sum())
        curva.append({"umbral": float(u), "precision": aciertos / max(int(tomadas.sum()), 1), "cobertura": cubiertas / max(total, 1)})
    suficientes = [p["umbral"] for p in curva if p["precision"] >= PRECISION_ACCION and p["umbral"] >= minimo]
    return (min(suficientes) if suficientes else float(UMBRALES_ACCION[-1])), curva


def ajustar_umbral(busqueda: GridSearchCV, probas: np.ndarray, y: list[str]) -> tuple[float, list[dict]]:
    """Umbral de confianza elegido con predicciones fuera de partición (nunca con prueba).

    Cada frase de entrenamiento se predice con un modelo que no la vio. Para cada umbral
    candidato, lo que queda por debajo se manda a fuera_de_dominio y se mide el F1 macro.
    El F1 suele ser máximo con el umbral más bajo (nunca decir "no sé"), pero un bot que
    responde cualquier cosa es peor que uno que admite no entender. Por eso se usa la regla
    de una desviación estándar: el umbral MÁS ALTO cuyo F1 queda a no más de una desviación
    estándar (la de la validación cruzada del modelo) del mejor. Gana prudencia sin perder
    más de lo que el modelo ya varía de una partición a otra.
    """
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
    probas = predecir_fuera_de_particion(busquedas[elegido], X, y)
    umbral, curva = ajustar_umbral(busquedas[elegido], probas, y)
    umbral_accion, curva_accion = ajustar_umbral_accion(probas, y, minimo=umbral)
    config = {"modelo": elegido, "umbral": umbral, "umbral_accion": umbral_accion, "candidatos": resumen, "curva_umbral": curva, "curva_umbral_accion": curva_accion}
    (MODELOS / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False))
    print(f"Elegido: {elegido}  umbral de confianza = {umbral}  umbral de acción = {umbral_accion}")
    return config


if __name__ == "__main__":
    main()
