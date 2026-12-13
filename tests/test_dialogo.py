import json
import re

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


def test_saludo_con_contenido_se_clasifica_por_el_contenido(encore):
    r = encore.responder(Estado(), "hola, quiero apartar un aula")
    assert r.intencion == "reservar_espacio" and r.atendido
    assert "/igef/tecnica/computo/aulas/reservar" in r.texto


def test_apartar_un_lugar_pregunta_y_recuerda_el_servicio(encore):
    estado = Estado()
    encore.responder(estado, "quiero apartar un lugar")
    assert estado.pregunta_pendiente == "servicio_espacio"
    r = encore.responder(estado, "aula")
    assert "/igef/tecnica/computo/aulas/reservar" in r.texto and estado.servicio == "aula"
    r = encore.responder(estado, "¿y cómo la cancelo?")
    assert r.intencion == "cancelar_solicitud"
    assert "/igef/tecnica/computo/aulas/reservaciones" in r.texto  # usa el slot servicio


def test_estado_sin_servicio_lo_pregunta(encore):
    estado = Estado()
    encore.responder(estado, "¿dónde veo cómo va mi solicitud?")
    assert estado.pregunta_pendiente == "servicio"
    r = encore.responder(estado, "pantallas")
    assert r.intencion == "estado_solicitud" and "/pantallas/solicitudes" in r.texto


def test_diagnostico_de_sesion_cuenta_pendiente(encore):
    estado = Estado()
    encore.responder(estado, "no me deja entrar")
    assert estado.paso == 1 and estado.pregunta_pendiente == "sesion_pendiente"
    r = encore.responder(estado, "sí")
    assert r.intencion == "cuenta_pendiente" and "perfil" in r.texto


def test_diagnostico_de_sesion_recorre_los_pasos(encore):
    estado = Estado()
    encore.responder(estado, "no puedo iniciar sesión")
    encore.responder(estado, "no")
    assert estado.paso == 2 and estado.pregunta_pendiente == "sesion_correo"
    r = encore.responder(estado, "no")
    assert "correo institucional" in r.texto and estado.paso == 0
    encore.responder(estado, "no puedo iniciar sesión")
    encore.responder(estado, "no")
    encore.responder(estado, "sí")
    assert estado.paso == 3
    r = encore.responder(estado, "sí")
    assert "administración" in r.texto and estado.pregunta_pendiente is None


def test_tema_con_servicio_conocido(encore):
    estado = Estado(servicio="vehiculo", pregunta_pendiente="tema")
    r = encore.responder(estado, "cancelarlo")
    assert r.intencion == "cancelar_solicitud" and "/vehiculos/apartado/solicitudes" in r.texto


def test_dato_propio_o_accion_se_cede(encore):
    for mensaje in ("¿cuántos días de licencia me quedan?", "cancela mi reservación del viernes"):
        r = encore.responder(Estado(), mensaje)
        assert r.intencion == "accion_o_dato_propio" and not r.atendido, mensaje


def test_accion_pide_sus_datos_uno_por_turno(encore):
    estado = Estado()
    r = encore.responder(estado, "levanta un reporte de cómputo porque mi impresora no imprime")
    assert r.intencion == "accion_solicitar_computo" and not r.atendido
    assert "proponer_solicitud" in r.texto and "tipo de servicio" in r.texto
    # La descripción ya venía en el mensaje («porque…»): solo falta el tipo de servicio.
    assert estado.datos == {"Descripción": "mi impresora no imprime"}
    r = encore.responder(estado, "impresión")
    assert "- Tipo de servicio: impresión" in r.texto and "- Descripción: mi impresora no imprime" in r.texto
    assert estado.accion is None and estado.datos == {}


def test_accion_toma_del_mensaje_lo_que_ya_trae(encore):
    estado = Estado()
    r = encore.responder(estado, "apártame el aula 3 el lunes de 10 a 12")
    assert estado.datos == {"Aula": "Aula 3", "Periodo": "el lunes", "Horario": "de 10 a 12"}
    assert "Ya tengo" in r.texto and "tipo de evento" in r.texto.lower()
    # La siguiente respuesta va al primer campo que falta, no al siguiente por posición.
    encore.responder(estado, "clase")
    assert estado.datos["Tipo de evento"] == "clase"


def test_accion_sin_datos_no_pregunta(encore):
    estado = Estado()
    r = encore.responder(estado, "muéstrame mis solicitudes")
    assert r.intencion == "accion_ver_solicitudes" and "ver_solicitudes" in r.texto
    assert estado.accion is None


def test_accion_se_abandona_o_se_cambia(encore):
    estado = Estado()
    encore.responder(estado, "apártame el aula 3 para el lunes")
    r = encore.responder(estado, "olvídalo")
    assert estado.accion is None and "reservación de aula" in r.texto
    encore.responder(estado, "apártame el aula 3 para el lunes")
    r = encore.responder(estado, "abre la página de mis avisos")
    assert r.intencion == "accion_abrir_pagina" and estado.datos == {}


def test_varias_acciones_se_ceden(encore):
    for mensaje in (
        "aparta el auditorio el viernes y marca mis avisos como leídos",
        "muéstrame mis solicitudes, ábreme la página de avisos",
        "aparta el aula, ábreme avisos",
        "reserva el aula 3. Luego marca mis avisos como leídos",
    ):
        r = encore.responder(Estado(), mensaje)
        assert r.varias and not r.atendido, mensaje
    for mensaje in ("muéstrame mis solicitudes", "aparta el aula y dime cómo se reserva", "apártame el aula de 10.30 a 12"):
        assert not encore.responder(Estado(), mensaje).varias, mensaje


def test_habla_de_usted_como_encore(encore):
    # Lo citado entre «» es texto literal de las pantallas de PSI, que sí tutean.
    texto = re.sub(r"«[^»]*»", "", json.dumps(encore.textos, ensure_ascii=False).lower())
    palabras = set(re.findall(r"[a-záéíóúñ]+", texto))
    assert not palabras & {"tu", "tus", "ti", "te", "tienes", "puedes", "quieres", "necesitas", "dime", "revisa", "cuéntame", "escríbeme"}


def test_accion_dudosa_se_cede_como_dato_propio(encore):
    encore.umbral_accion, original = 1.01, encore.umbral_accion
    try:
        r = encore.responder(Estado(), "apártame el aula 3 para el lunes")
    finally:
        encore.umbral_accion = original
    assert r.intencion == "accion_o_dato_propio" and not r.atendido


def test_tema_nuevo_cancela_la_pregunta(encore):
    estado = Estado()
    encore.responder(estado, "quiero apartar un lugar")
    r = encore.responder(estado, "quiero publicar un video en las pantallas")
    assert r.intencion == "pantallas" and estado.pregunta_pendiente is None


def test_reinicio_por_comando_y_por_intencion(encore):
    estado = Estado()
    encore.responder(estado, "quiero apartar un lugar")
    encore.responder(estado, "/reiniciar")
    assert estado == Estado()
    encore.responder(estado, "quiero apartar un lugar")
    r = encore.responder(estado, "olvida lo anterior, empecemos de nuevo")
    assert r.intencion == "reiniciar" and estado == Estado()


def test_fuera_de_dominio_y_fallback_no_son_atendidos(encore):
    assert not encore.responder(Estado(), "¿a qué hora abre la cafetería?").atendido
    r = encore.responder(Estado(), "xq zzz")
    assert r.intencion == "fallback" and not r.atendido


def test_cada_intencion_tiene_tres_variantes(encore):
    for nombre, intencion in encore.textos["intenciones"].items():
        assert len(intencion["respuestas"]) >= 3, nombre
    for nombre, variantes in {**encore.textos["preguntas"], **encore.textos["sistema"]}.items():
        assert len(variantes) >= 3, nombre


def test_nunca_dice_rechazar(encore):
    assert "rechaz" not in json.dumps(encore.textos, ensure_ascii=False).lower()


def test_servicio_por_lexico():
    from src.dialogo import servicio_por_lexico

    assert servicio_por_lexico("hay ratas en el almacen") == "mantenimiento"
    assert servicio_por_lexico("el proyector del auditorio no prende") == "computo"
    assert servicio_por_lexico("hay vehiculo electrico") == "vehiculo"
    assert servicio_por_lexico("quien pinto la mona lisa") is None


def test_respaldo_por_lexico_contesta_el_servicio(encore):
    # Palabras que el clasificador casi no vio: el léxico dice el servicio, el verbo si es estado o cancelar.
    assert encore.responder(Estado(), "hay ratas en el almacén").intencion == "mantenimiento"
    assert encore.responder(Estado(), "cómo libero el aula que aparté").intencion == "cancelar_solicitud"


def test_pregunta_por_sus_datos_se_cede(encore):
    r = encore.responder(Estado(), "¿quién atendió mi reporte de mantenimiento?")
    assert r.intencion == "accion_o_dato_propio" and not r.atendido
