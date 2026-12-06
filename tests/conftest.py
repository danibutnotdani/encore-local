import pytest

from src.entrenar import MODELOS


@pytest.fixture(scope="session")
def encore():
    # Las pruebas del diálogo usan el modelo real; si aún no se entrenó, se entrena aquí.
    if not (MODELOS / "config.json").exists():
        from src.entrenar import main

        main()
    from src.dialogo import Encore

    return Encore.cargar(semilla=1)
