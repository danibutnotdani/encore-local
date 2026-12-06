"""Interfaz web de Encore local con Streamlit.

Uso:  streamlit run app/streamlit_app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Streamlit ejecuta este archivo como script: agregamos la raíz para importar src.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.dialogo import Encore, Estado  # noqa: E402


@st.cache_resource
def cargar_encore() -> Encore:
    # Se carga una vez por proceso; el estado de cada persona va en su sesión.
    return Encore.cargar()


def reiniciar() -> None:
    st.session_state.estado = Estado()
    st.session_state.historial = []


st.set_page_config(page_title="Encore: el asistente de PSI")
st.title("Encore: el asistente de PSI con un clasificador de intenciones")
st.caption("Asistente de soporte técnico de la plataforma, con TF-IDF y regresión logística. Resuelve dudas sobre el uso de PSI y, si pide una acción, elige la herramienta de PSI y le pide sus datos.")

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

if mensaje := st.chat_input("Escriba su duda sobre PSI…"):
    r = cargar_encore().responder(st.session_state.estado, mensaje)
    detalle = f"{r.intencion} · confianza {r.confianza:.2f}" + (" · varias acciones" if r.varias else "")
    st.session_state.historial += [("user", mensaje, None), ("assistant", r.texto, detalle)]
    st.rerun()  # vuelve a dibujar con el historial y el contexto ya actualizados
