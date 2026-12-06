from src.dialogo import Estado, respuesta_corta


def test_respuestas_cortas():
    assert respuesta_corta("si") == "si"
    assert respuesta_corta("ya funciona") == "si"
    assert respuesta_corta("ya lo hice") == "hecho"
    assert respuesta_corta("ya lo hice pero sigue igual") == "no"
    assert respuesta_corta("no me conecta el wifi de la oficina para nada") is None


def test_contexto_de_tres_turnos_wifi(chatbot):
    estado = Estado()
    assert chatbot.responder(estado, "no tengo internet").intencion == "sin_internet"
    assert estado.pregunta_pendiente == "tipo_conexion"
    chatbot.responder(estado, "wifi")
    assert estado.tipo_conexion == "wifi" and estado.pregunta_pendiente == "detecta_redes"
    r = chatbot.responder(estado, "no")
    assert r.intencion == "wifi_no_aparece" and estado.detecta_redes is False
    assert estado.pregunta_pendiente == "resuelto"


def test_ya_lo_hice_depende_de_la_pregunta(chatbot):
    estado = Estado()
    chatbot.responder(estado, "el internet está lentísimo")
    assert estado.pregunta_pendiente == "ya_reinicio"
    chatbot.responder(estado, "ya lo hice")  # aquí «ya lo hice» = sí reinicié
    assert estado.pregunta_pendiente == "resuelto"
    chatbot.responder(estado, "ya lo hice")  # aquí no dice si funcionó: se vuelve a preguntar
    assert estado.pregunta_pendiente == "resuelto"
    r = chatbot.responder(estado, "no, sigue igual")
    assert "solicitud" in r.texto and r.atendido


def test_mensaje_de_error_reclasifica(chatbot):
    estado = Estado()
    chatbot.responder(estado, "veo la red pero no me deja conectarme")
    assert estado.pregunta_pendiente == "mensaje_error"
    r = chatbot.responder(estado, "dice que la contraseña es incorrecta")
    assert r.intencion == "contrasena_wifi" and estado.mensaje_error


def test_tema_nuevo_cancela_la_pregunta(chatbot):
    estado = Estado()
    chatbot.responder(estado, "no tengo internet")
    r = chatbot.responder(estado, "la impresora del pasillo no imprime")
    assert r.intencion == "impresora_red"


def test_ambiguedad_pide_aclaracion(chatbot):
    estado = Estado()
    chatbot.responder(estado, "no tengo red")
    assert estado.pregunta_pendiente == "aclaracion" and len(estado.candidatos) == 2
    assert chatbot.responder(estado, "por cable").intencion == "ethernet_no_funciona"


def test_reinicio_por_comando_y_por_intencion(chatbot):
    estado = Estado()
    chatbot.responder(estado, "no tengo internet")
    chatbot.responder(estado, "/reiniciar")
    assert estado == Estado()
    chatbot.responder(estado, "no tengo internet")
    r = chatbot.responder(estado, "olvida lo anterior, empecemos de nuevo")
    assert r.intencion == "reiniciar" and estado == Estado()


def test_fuera_de_dominio_y_fallback_no_son_atendidos(chatbot):
    assert not chatbot.responder(Estado(), "¿a qué hora abre la cafetería?").atendido
    r = chatbot.responder(Estado(), "xq zzz")
    assert r.intencion == "fallback" and not r.atendido


def test_cada_intencion_tiene_tres_variantes(chatbot):
    for nombre, intencion in chatbot.textos["intenciones"].items():
        assert len(intencion["respuestas"]) >= 3, nombre
    for nombre, variantes in {**chatbot.textos["preguntas"], **chatbot.textos["sistema"]}.items():
        assert len(variantes) >= 3, nombre
