"""Evaluación final con el conjunto de prueba, que se usa aquí UNA sola vez.

Mide los dos modelos ya entrenados (sin reentrenar ni ajustar nada con estos datos),
dibuja sus matrices de confusión, lista los errores del modelo elegido y corre las
pruebas conversacionales, que quedan escritas en docs/conversaciones.md.

Uso:  python -m src.evaluar   (después de python -m src.entrenar)
"""

import json

import joblib
import matplotlib

matplotlib.use("Agg")  # sin ventana: solo se guardan los PNG
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay, accuracy_score, classification_report, precision_recall_fscore_support

from src.entrenar import CANDIDATOS, MODELOS, RAIZ, ajustar_umbral_accion, cargar

DOCS = RAIZ / "docs"
FIGURAS = DOCS / "figuras"


def medir(y_real: list[str], y_pred: list[str]) -> dict:
    precision, recall, f1, _ = precision_recall_fscore_support(y_real, y_pred, average="macro", zero_division=0)
    return {"accuracy": accuracy_score(y_real, y_pred), "precision_macro": precision, "recall_macro": recall, "f1_macro": f1}


def dibujar_matriz(nombre: str, y_real: list[str], y_pred: list[str]) -> None:
    fig, ax = plt.subplots(figsize=(9, 8))
    ConfusionMatrixDisplay.from_predictions(y_real, y_pred, ax=ax, xticks_rotation=60, colorbar=False, cmap="Blues")
    ax.set_title(f"Matriz de confusión: {nombre}")
    fig.tight_layout()
    fig.savefig(FIGURAS / f"matriz_{nombre}.png", dpi=150)
    plt.close(fig)


def main() -> dict:
    X, y = cargar("test.csv")
    FIGURAS.mkdir(parents=True, exist_ok=True)
    config = json.loads((MODELOS / "config.json").read_text())
    resultados = {}
    for nombre in CANDIDATOS:
        modelo = joblib.load(MODELOS / f"{nombre}.joblib")
        pred = modelo.predict(X).tolist()
        resultados[nombre] = medir(y, pred)
        dibujar_matriz(nombre, y, pred)
        print(f"\n=== {nombre} ===")
        print(classification_report(y, pred, zero_division=0))
        if nombre == config["modelo"]:
            # La ruta de acciones con el umbral ya fijado en entrenamiento: aquí solo se mide.
            _, curva = ajustar_umbral_accion(modelo.predict_proba(X), y)
            ruta_acciones = next(p for p in curva if p["umbral"] == config["umbral_accion"])
            probas = modelo.predict_proba(X).max(axis=1)
            errores = [
                {"texto": t, "real": r, "predicho": p, "confianza": round(float(c), 3)}
                for t, r, p, c in zip(X, y, pred, probas)
                if r != p
            ]

    print("\nComparación (prueba):")
    for nombre, m in resultados.items():
        print(f"  {nombre:22s} " + "  ".join(f"{k}={v:.3f}" for k, v in m.items()))
    print(f"\nErrores de {config['modelo']}:")
    for e in errores:
        print(f"  «{e['texto']}»  real={e['real']}  predicho={e['predicho']}  confianza={e['confianza']}")

    print(f"\nRuta de acciones (umbral {config['umbral_accion']}): precisión {ruta_acciones['precision']:.3f}, cobertura {ruta_acciones['cobertura']:.3f}")

    salida = {"modelo_elegido": config["modelo"], "metricas_prueba": resultados, "ruta_acciones_prueba": ruta_acciones, "errores": errores}
    (DOCS / "resultados.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False))

    # Las pruebas conversacionales usan Encore local completo (modelo + umbral + estado).
    from src.pruebas_conversacionales import escribir_conversaciones

    escribir_conversaciones(DOCS / "conversaciones.md")
    return salida


if __name__ == "__main__":
    main()
