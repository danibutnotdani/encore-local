from app import servidor


def test_responde_con_el_contrato():
    codigo, datos = servidor.atender({"conversacionId": "a", "mensaje": "¿cómo pido un vehículo?"})
    assert codigo == 200
    assert set(datos) == {"intencion", "confianza", "respuesta", "atendido"}
    assert datos["atendido"] is True


def test_el_estado_es_por_conversacion():
    servidor.atender({"conversacionId": "b", "mensaje": "quiero apartar un auditorio"})
    _, en_b = servidor.atender({"conversacionId": "b", "mensaje": "¿y cómo la cancelo?"})
    _, en_c = servidor.atender({"conversacionId": "c", "mensaje": "¿y cómo la cancelo?"})
    assert "/auditorios/reservaciones" in en_b["respuesta"]  # b recuerda el servicio
    assert "/auditorios/" not in en_c["respuesta"]  # c no lo sabe y lo pregunta


def test_dato_propio_no_es_atendido():
    _, datos = servidor.atender({"conversacionId": "d", "mensaje": "¿cuántos días de licencia me quedan?"})
    assert datos["atendido"] is False


def test_valida_la_entrada():
    assert servidor.atender({"conversacionId": "", "mensaje": "hola"})[0] == 400
    assert servidor.atender({"conversacionId": "a", "mensaje": "x" * 5000})[0] == 400
    assert servidor.atender({"mensaje": "hola"})[0] == 400
