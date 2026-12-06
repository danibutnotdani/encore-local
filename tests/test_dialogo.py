import json

from src.dialogo import Estado, detectar_servicio, quitar_saludo, respuesta_corta


def test_respuestas_cortas():
    assert respuesta_corta("si") == "si"
    assert respuesta_corta("ya") == "si"
    assert respuesta_corta("no, todavia no") == "no"
    assert respuesta_corta("no me deja entrar a la plataforma con mi cuenta nueva") is None


def test_quitar_saludo_solo_si_queda_contenido():
    assert quitar_saludo("hola quiero apartar un aula") == "quiero apartar un aula"
    assert quitar_saludo("buenas tardes como pido un vehiculo") == "como pido un vehiculo"
    assert quitar_saludo("hola") == "hola"


def test_detectar_servicio():
    assert detectar_servicio("quiero el auditorio") == "auditorio"
    assert detectar_servicio("un salon para mi clase") == "aula"
    assert detectar_servicio("la pluma no abre") == "estacionamiento"
    assert detectar_servicio("como estas") is None


def test_saludo_con_contenido_se_clasifica_por_el_contenido(chatbot):
    r = chatbot.responder(Estado(), "hola, quiero apartar un aula")
    assert r.intencion == "reservar_espacio" and r.atendido
    assert "/igef/tecnica/computo/aulas/reservar" in r.texto


def test_apartar_un_lugar_pregunta_y_recuerda_el_servicio(chatbot):
    estado = Estado()
    chatbot.responder(estado, "quiero apartar un lugar")
    assert estado.pregunta_pendiente == "servicio_espacio"
    r = chatbot.responder(estado, "aula")
    assert "/igef/tecnica/computo/aulas/reservar" in r.texto and estado.servicio == "aula"
    r = chatbot.responder(estado, "¿y cómo la cancelo?")
    assert r.intencion == "cancelar_solicitud"
    assert "/igef/tecnica/computo/aulas/reservaciones" in r.texto  # usa el slot servicio


def test_estado_sin_servicio_lo_pregunta(chatbot):
    estado = Estado()
    chatbot.responder(estado, "¿dónde veo cómo va mi solicitud?")
    assert estado.pregunta_pendiente == "servicio"
    r = chatbot.responder(estado, "pantallas")
    assert r.intencion == "estado_solicitud" and "/pantallas/solicitudes" in r.texto


def test_diagnostico_de_sesion_cuenta_pendiente(chatbot):
    estado = Estado()
    chatbot.responder(estado, "no me deja entrar")
    assert estado.paso == 1 and estado.pregunta_pendiente == "sesion_pendiente"
    r = chatbot.responder(estado, "sí")
    assert r.intencion == "cuenta_pendiente" and "perfil" in r.texto


def test_diagnostico_de_sesion_recorre_los_pasos(chatbot):
    estado = Estado()
    chatbot.responder(estado, "no puedo iniciar sesión")
    chatbot.responder(estado, "no")
    assert estado.paso == 2 and estado.pregunta_pendiente == "sesion_correo"
    r = chatbot.responder(estado, "no")
    assert "correo institucional" in r.texto and estado.paso == 0
    chatbot.responder(estado, "no puedo iniciar sesión")
    chatbot.responder(estado, "no")
    chatbot.responder(estado, "sí")
    assert estado.paso == 3
    r = chatbot.responder(estado, "sí")
    assert "administración" in r.texto and estado.pregunta_pendiente is None


def test_tema_con_servicio_conocido(chatbot):
    estado = Estado(servicio="vehiculo", pregunta_pendiente="tema")
    r = chatbot.responder(estado, "cancelarlo")
    assert r.intencion == "cancelar_solicitud" and "/vehiculos/apartado/solicitudes" in r.texto


def test_dato_propio_o_accion_se_cede(chatbot):
    for mensaje in ("¿cuántos días de licencia me quedan?", "cancela mi reservación del viernes"):
        r = chatbot.responder(Estado(), mensaje)
        assert r.intencion == "accion_o_dato_propio" and not r.atendido, mensaje


def test_tema_nuevo_cancela_la_pregunta(chatbot):
    estado = Estado()
    chatbot.responder(estado, "quiero apartar un lugar")
    r = chatbot.responder(estado, "quiero publicar un video en las pantallas")
    assert r.intencion == "pantallas" and estado.pregunta_pendiente is None


def test_reinicio_por_comando_y_por_intencion(chatbot):
    estado = Estado()
    chatbot.responder(estado, "quiero apartar un lugar")
    chatbot.responder(estado, "/reiniciar")
    assert estado == Estado()
    chatbot.responder(estado, "quiero apartar un lugar")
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


def test_nunca_dice_rechazar(chatbot):
    assert "rechaz" not in json.dumps(chatbot.textos, ensure_ascii=False).lower()
