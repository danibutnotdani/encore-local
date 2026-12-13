"""Interfaz web de Encore local con Streamlit.

Uso:  streamlit run app/streamlit_app.py
"""

import os
import re
import sys
from pathlib import Path

import streamlit as st

# Streamlit ejecuta este archivo como script: agregamos la raíz para importar src.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.dialogo import Encore, Estado  # noqa: E402

# Las respuestas enlazan rutas relativas de PSI (/igef/...): aquí se completan con la dirección de la plataforma.
PSI_URL = os.environ.get("PSI_URL", "https://psi.geofisica.unam.mx").rstrip("/")
_ENLACE_RELATIVO = re.compile(r"\]\((/[^)]*)\)")

EJEMPLOS = [
    "¿Dónde veo mis reservaciones de aulas?",
    "kiero publicar un bideo en las pantayas",
    "no me deja entrar",
    "levanta una solicitud de cómputo porque mi impresora no imprime",
    "¿Quién ganó el mundial?",
]

# Cómo se nombra cada servicio en el panel lateral.
NOMBRES_SERVICIO = {
    "aula": "Aulas", "auditorio": "Auditorios", "estacionamiento": "Estacionamiento", "vehiculo": "Vehículos",
    "computo": "Cómputo", "mantenimiento": "Mantenimiento", "pantallas": "Pantallas", "licencias": "Licencias de Consejo",
}


@st.cache_resource
def cargar_encore() -> Encore:
    # Se carga una vez por proceso; el estado de cada persona va en su sesión.
    return Encore.cargar()


def reiniciar() -> None:
    st.session_state.estado = Estado()
    st.session_state.historial = []


def con_enlaces_completos(texto: str) -> str:
    return _ENLACE_RELATIVO.sub(lambda m: f"]({PSI_URL}{m.group(1)})", texto)


def enviar(mensaje: str) -> None:
    r = cargar_encore().responder(st.session_state.estado, mensaje)
    if r.atendido:
        camino = "Contestó Encore local"
    elif r.intencion.startswith("accion_") and r.intencion != "accion_o_dato_propio":
        camino = "Acción: en PSI la hace la plataforma"
    else:
        camino = "En PSI pasaría al agente completo"
    detalle = f"{camino} · intención «{r.intencion}» · confianza {r.confianza:.2f}" + (" · varias acciones" if r.varias else "")
    st.session_state.historial += [("user", mensaje, None), ("assistant", con_enlaces_completos(r.texto), detalle)]


st.set_page_config(page_title="Encore", page_icon="✨", layout="centered")
st.title("Encore")
st.caption("Un asistente de IA con un clasificador de intenciones (TF-IDF y regresión logística) para la Plataforma de Servicios Institucionales: resuelve dudas de uso, pide los datos de las acciones frecuentes y reconoce lo que no le toca.")

if "estado" not in st.session_state:
    reiniciar()

with st.sidebar:
    st.button("Nueva conversación", on_click=reiniciar, use_container_width=True, type="primary")
    estado = st.session_state.estado
    st.subheader("Lo que recuerda")
    st.markdown(
        "\n".join(
            [
                f"- **Servicio:** {NOMBRES_SERVICIO.get(estado.servicio, '—') if estado.servicio else '—'}",
                f"- **Pregunta pendiente:** {estado.pregunta_pendiente or '—'}",
                f"- **Paso del diagnóstico:** {estado.paso or '—'}",
                f"- **Acción en curso:** {estado.accion.removeprefix('accion_').replace('_', ' ') if estado.accion else '—'}",
                f"- **Turnos:** {estado.turnos}",
            ]
        )
    )
    if estado.datos:
        st.markdown("**Datos de la acción:**")
        st.markdown("\n".join(f"- {campo}: {valor}" for campo, valor in estado.datos.items()))

if not st.session_state.historial:
    st.markdown("**Pruebe con:**")
    for ejemplo in EJEMPLOS:
        if st.button(ejemplo, use_container_width=True):
            enviar(ejemplo)
            st.rerun()

for rol, texto, detalle in st.session_state.historial:
    with st.chat_message(rol):
        st.markdown(texto)
        if detalle:
            st.caption(detalle)

if mensaje := st.chat_input("Escriba su duda sobre PSI…"):
    enviar(mensaje)
    st.rerun()  # vuelve a dibujar con el historial y el contexto ya actualizados
