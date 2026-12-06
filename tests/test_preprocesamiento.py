from src.preprocesamiento import normalizar, raices, tokenizar


def test_normaliza_minusculas_acentos_y_puntuacion():
    assert normalizar("¡NO me CONECTA el Wi-Fi!") == "no me conecta el wi fi"
    assert normalizar("Contraseña inválida.") == "contraseña invalida"


def test_conserva_ip_y_codigos_de_error():
    assert normalizar("Mi IP es 169.254.10.2.") == "mi ip es 169.254.10.2"
    assert "dns_probe_finished_nxdomain" in normalizar("ERR: DNS_PROBE_FINISHED_NXDOMAIN")


def test_quita_stopwords_pero_no_negaciones():
    assert tokenizar("no tengo internet en la oficina") == ["no", "tengo", "internet", "oficina"]
    assert "sin" in tokenizar("sin internet")


def test_stemming_agrupa_variantes():
    assert raices("conecta")[0] == raices("conectarme")[0] == raices("conectar")[0]


def test_el_pipeline_guardado_preprocesa_por_dentro(chatbot):
    # El modelo cargado con joblib trae el preprocesamiento: entra texto crudo, sale la intención.
    modelo = chatbot.modelo
    assert modelo.predict(["NO ME CONECTA EL WIFI!!!"])[0] == modelo.predict(["no me conecta el wifi"])[0]
