"""Pruebas conversacionales: guiones que recorren el chatbot completo.

Cubren lo que pide la evaluación funcional: paráfrasis, frases nuevas, una conversación
de 3 o más turnos relacionados, preguntas ambiguas, fuera de dominio y reinicio. Cada
guion corre con un estado nuevo y una semilla fija, así el resultado es reproducible.
"""

from pathlib import Path

from src.dialogo import Chatbot, Estado

GUIONES = {
    "Paráfrasis de una misma intención": ["mi celular ve la red pero no logra conectarse", "/reiniciar", "mi lap no agarra el wifi aunque sí lo veo"],
    "Frases nuevas con faltas de ortografía": ["la impresora no inprime", "/reiniciar", "el dns no resuelbe nada"],
    "Contexto de varios turnos (sin internet por wifi)": ["no tengo internet", "wifi", "sí", "dice que la contraseña es incorrecta", "ya lo hice", "no, sigue igual"],
    "Contexto con «ya lo hice» (internet lento)": ["el internet está lentísimo", "ya lo hice", "no"],
    "Pregunta ambigua (dos intenciones cercanas)": ["no tengo red", "por cable"],
    "Pregunta ambigua (confianza baja, pero menciona el medio)": ["el wifi no funciona", "no"],
    "Fuera de dominio": ["¿a qué hora abre la cafetería?", "¿me prestas un proyector?"],
    "Reinicio por intención": ["no tengo internet", "olvida lo anterior, empecemos de nuevo", "sí"],
}


def correr_guion(chatbot: Chatbot, mensajes: list[str]) -> list[tuple[str, object]]:
    estado = Estado()
    return [(m, chatbot.responder(estado, m)) for m in mensajes]


def escribir_conversaciones(ruta: Path, semilla: int = 7) -> None:
    chatbot = Chatbot.cargar(semilla=semilla)
    lineas = ["# Conversaciones de ejemplo", "", "Generadas con `python -m src.evaluar` (semilla fija). Entre corchetes: intención, confianza y si lo atendió el soporte.", ""]
    for titulo, mensajes in GUIONES.items():
        lineas += [f"## {titulo}", ""]
        for mensaje, r in correr_guion(chatbot, mensajes):
            lineas.append(f"**Usuario:** {mensaje}  ")
            lineas.append(f"**Bot** [{r.intencion}, {r.confianza:.2f}, atendido={r.atendido}]: " + r.texto.replace("\n", "  \n"))
            lineas.append("")
    ruta.write_text("\n".join(lineas))
