"""Interfaz web del chatbot con Streamlit.

Uso:  streamlit run app/streamlit_app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Streamlit ejecuta este archivo como script: agregamos la raíz para importar src.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.dialogo import Chatbot, Estado  # noqa: E402


@st.cache_resource
def cargar_chatbot() -> Chatbot:
    # Se carga una vez por proceso; el estado de cada persona va en su sesión.
    return Chatbot.cargar()


def reiniciar() -> None:
    st.session_state.estado = Estado()
    st.session_state.historial = []


st.set_page_config(page_title="Ayuda de PSI")
st.title("Ayuda de PSI")
st.caption("Clasificador de intenciones con TF-IDF y regresión logística. Resuelve dudas sobre el uso de la plataforma y, si pides una acción, elige la herramienta de PSI y te pide sus datos.")

if "estado" not in st.session_state:
    reiniciar()

with st.sidebar:
    st.button("Reiniciar conversación", on_click=reiniciar, use_container_width=True)
    estado = st.session_state.estado
    st.subheader("Contexto")
    st.write(
        {
            "servicio": estado.servicio,
            "pregunta_pendiente": estado.pregunta_pendiente,
            "paso": estado.paso,
            "accion": estado.accion,
            "datos": estado.datos,
            "turnos": estado.turnos,
        }
    )

for rol, texto, detalle in st.session_state.historial:
    with st.chat_message(rol):
        st.markdown(texto)
        if detalle:
            st.caption(detalle)

if mensaje := st.chat_input("Escribe tu duda sobre PSI…"):
    r = cargar_chatbot().responder(st.session_state.estado, mensaje)
    detalle = f"{r.intencion} · confianza {r.confianza:.2f}" + (" · varias acciones" if r.varias else "")
    st.session_state.historial += [("user", mensaje, None), ("assistant", r.texto, detalle)]
    st.rerun()  # vuelve a dibujar con el historial y el contexto ya actualizados
