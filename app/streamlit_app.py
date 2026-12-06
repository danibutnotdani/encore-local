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


st.set_page_config(page_title="Soporte de red")
st.title("Asistente de soporte de red")
st.caption("Clasificador de intenciones con TF-IDF y regresión logística. Solo atiende problemas de red y conectividad.")

if "estado" not in st.session_state:
    reiniciar()

with st.sidebar:
    st.button("Reiniciar conversación", on_click=reiniciar, use_container_width=True)
    estado = st.session_state.estado
    st.subheader("Contexto")
    st.write(
        {
            "tipo_conexion": estado.tipo_conexion,
            "detecta_redes": estado.detecta_redes,
            "mensaje_error": estado.mensaje_error,
            "pregunta_pendiente": estado.pregunta_pendiente,
            "turnos": estado.turnos,
        }
    )

for rol, texto, detalle in st.session_state.historial:
    with st.chat_message(rol):
        st.markdown(texto)
        if detalle:
            st.caption(detalle)

if mensaje := st.chat_input("Describe tu problema de red…"):
    r = cargar_chatbot().responder(st.session_state.estado, mensaje)
    detalle = f"{r.intencion} · confianza {r.confianza:.2f}"
    st.session_state.historial += [("user", mensaje, None), ("assistant", r.texto, detalle)]
    st.rerun()  # vuelve a dibujar con el historial y el contexto ya actualizados
