"""Pruebas conversacionales: guiones que recorren Encore local completo.

Cubren lo que pide la evaluación funcional: paráfrasis, frases nuevas, una conversación
de 3 o más turnos relacionados, preguntas ambiguas, fuera de dominio, reinicio y las acciones
(herramienta elegida y datos pedidos turno a turno). Cada
guion corre con un estado nuevo y una semilla fija, así el resultado es reproducible.
"""

from pathlib import Path

from src.dialogo import Encore, Estado

GUIONES = {
    "Paráfrasis de una misma intención": ["¿dónde pido el sticker para el coche?", "/reiniciar", "necesito el engomado para meter mi carro al instituto"],
    "Frases nuevas con faltas de ortografía": ["kiero publicar un bideo en las pantayas", "/reiniciar", "se descompuso la yave del baño"],
    "Contexto de varios turnos (apartar un lugar y cancelarlo)": ["quiero apartar un lugar", "aula", "¿y cómo la cancelo?", "¿y dónde veo si ya me la aprobaron?"],
    "Diagnóstico de inicio de sesión (cuenta pendiente)": ["no me deja entrar", "sí"],
    "Diagnóstico de inicio de sesión (tres pasos)": ["no puedo iniciar sesión", "no", "sí", "no"],
    "Saludo con contenido": ["hola, quiero apartar un aula", "gracias"],
    "Falta el servicio: Encore lo pregunta y lo recuerda": ["¿dónde veo cómo va mi solicitud?", "pantallas", "¿y si la quiero cancelar?"],
    "Dato propio o acción sin herramienta (se cede al agente completo)": ["¿cuántos días de licencia me quedan?", "cancela mi reservación del viernes"],
    "Acción con formulario: los datos se piden uno por turno": ["levanta un reporte de cómputo porque mi impresora no imprime", "impresión", "La impresora del cubículo 12 no imprime"],
    "Acción que se abandona y acción que se cambia por otra": ["apártame el aula 3 para el lunes", "olvídalo", "apártame el aula 3 para el lunes", "abre la página de mis avisos"],
    "Acciones sin datos": ["muéstrame mis solicitudes", "marca todas mis notificaciones como leídas"],
    "Varias acciones en un mensaje (se cede al agente completo)": ["aparta el auditorio el viernes y marca mis avisos como leídos", "/reiniciar", "aparta el aula, ábreme avisos"],
    "Fuera de dominio": ["¿a qué hora abre la cafetería?", "¿quién ganó el partido?"],
    "Reinicio por intención": ["quiero apartar un lugar", "olvida lo anterior, empecemos de nuevo", "aula"],
}


def correr_guion(encore: Encore, mensajes: list[str]) -> list[tuple[str, object]]:
    estado = Estado()
    return [(m, encore.responder(estado, m)) for m in mensajes]


def escribir_conversaciones(ruta: Path, semilla: int = 7) -> None:
    encore = Encore.cargar(semilla=semilla)
    lineas = ["# Conversaciones de ejemplo", "", "Generadas con `python -m src.evaluar` (semilla fija). Entre corchetes: intención, confianza y si lo atendió Encore local sin el agente completo.", ""]
    for titulo, mensajes in GUIONES.items():
        lineas += [f"## {titulo}", ""]
        for mensaje, r in correr_guion(encore, mensajes):
            lineas.append(f"**Usuario:** {mensaje}  ")
            varias = ", varias=True" if r.varias else ""
            lineas.append(f"**Encore** [{r.intencion}, {r.confianza:.2f}, atendido={r.atendido}{varias}]: " + r.texto.replace("\n", "  \n"))
            lineas.append("")
    ruta.write_text("\n".join(lineas))
