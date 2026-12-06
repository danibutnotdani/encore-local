from app import servidor


def test_responde_con_el_contrato():
    codigo, datos = servidor.atender({"conversacionId": "a", "mensaje": "no tengo internet"})
    assert codigo == 200
    assert set(datos) == {"intencion", "confianza", "respuesta", "atendido"}
    assert datos["atendido"] is True


def test_el_estado_es_por_conversacion():
    servidor.atender({"conversacionId": "b", "mensaje": "no tengo internet"})
    _, en_b = servidor.atender({"conversacionId": "b", "mensaje": "cable"})
    _, en_c = servidor.atender({"conversacionId": "c", "mensaje": "sí"})
    assert en_b["intencion"] == "ethernet_no_funciona"
    assert en_c["atendido"] is False  # sin contexto, «sí» no dice nada


def test_valida_la_entrada():
    assert servidor.atender({"conversacionId": "", "mensaje": "hola"})[0] == 400
    assert servidor.atender({"conversacionId": "a", "mensaje": "x" * 5000})[0] == 400
    assert servidor.atender({"mensaje": "hola"})[0] == 400
