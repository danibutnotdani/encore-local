from src.preprocesamiento import normalizar, raices, tokenizar


def test_normaliza_minusculas_acentos_y_puntuacion():
    assert normalizar("¡NO me DEJA entrar a PSI!") == "no me deja entrar a psi"
    assert normalizar("Reservación del año.") == "reservacion del año"


def test_conserva_numeros():
    assert normalizar("El aula 3, a las 10.30.") == "el aula 3 a las 10.30"


def test_quita_stopwords_pero_no_negaciones():
    assert tokenizar("no me deja entrar a la plataforma") == ["no", "deja", "entrar", "plataforma"]
    assert "sin" in tokenizar("sigo sin acceso")


def test_stemming_agrupa_variantes():
    assert raices("cancelo")[0] == raices("cancelar")[0] == raices(normalizar("cancelación"))[0]


def test_el_pipeline_guardado_preprocesa_por_dentro(chatbot):
    # El modelo cargado con joblib trae el preprocesamiento: entra texto crudo, sale la intención.
    modelo = chatbot.modelo
    assert modelo.predict(["¿¿CÓMO RESERVO UN AULA??"])[0] == modelo.predict(["como reservo un aula"])[0]
