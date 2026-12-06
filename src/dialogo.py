"""Gestor de diálogo: clasificador + contexto de varios turnos + respuestas.

Flujo de cada turno (Chatbot.responder):
  recibir -> procesar -> clasificar -> consultar contexto -> decidir -> mostrar -> actualizar estado

El contexto es una máquina de estados sencilla con tres slots:
- servicio: de qué servicio de PSI se habla (aula, auditorio, estacionamiento...);
- pregunta_pendiente: lo que el bot preguntó en el turno anterior;
- paso: en qué paso va el diagnóstico de "no puedo entrar".
Así «aula», «sí» o «¿y cómo la cancelo?» se entienden por lo que ya se dijo, aunque por sí
solos no le digan nada al clasificador.
"""

import json
import random
import re
from dataclasses import dataclass
from pathlib import Path

import joblib

from src.preprocesamiento import normalizar

RAIZ = Path(__file__).resolve().parent.parent

# Las intenciones que son dudas de uso de PSI y que el bot sabe contestar. Saludo,
# despedida, reinicio, fuera de dominio y acciones o datos propios no lo son: PSI las
# deja pasar a Encore (atendido = False).
DOMINIO_PSI = {
    "cuenta_pendiente",
    "iniciar_sesion",
    "reservar_espacio",
    "estacionamiento",
    "vehiculo",
    "soporte_computo",
    "mantenimiento",
    "pantallas",
    "licencias_consejo",
    "estado_solicitud",
    "cancelar_solicitud",
    "notificaciones",
    "codigo_acceso",
}

# La intención de cada servicio, y al revés: el servicio que fija cada intención.
INTENCION_DE_SERVICIO = {
    "aula": "reservar_espacio",
    "auditorio": "reservar_espacio",
    "estacionamiento": "estacionamiento",
    "vehiculo": "vehiculo",
    "computo": "soporte_computo",
    "mantenimiento": "mantenimiento",
    "pantallas": "pantallas",
    "licencias": "licencias_consejo",
}
SERVICIO_DE_INTENCION = {i: s for s, i in INTENCION_DE_SERVICIO.items() if i != "reservar_espacio"}

# Si las dos intenciones más probables están a menos de esta distancia, no adivinamos:
# preguntamos cuál es. Valor fijo, elegido a mano; el umbral de "no sé" sí se ajusta con
# validación cruzada (src/entrenar.py).
MARGEN_ACLARACION = 0.10

# Una respuesta corta se interpreta por contexto; un mensaje largo es un tema nuevo.
PALABRAS_RESPUESTA_CORTA = 6

COMANDO_REINICIO = {"/reiniciar", "/reset"}

# Palabras que delatan el servicio (sobre texto ya normalizado: sin acentos).
_SERVICIOS = [
    ("auditorio", re.compile(r"\bauditori")),
    ("aula", re.compile(r"\b(aula|salon)")),
    ("estacionamiento", re.compile(r"\b(estacionami|sticker|pluma|placa)")),
    ("vehiculo", re.compile(r"\b(vehicul|camioneta)")),
    ("computo", re.compile(r"\b(computo|computadora|laptop|impresora)")),
    ("mantenimiento", re.compile(r"\b(mantenimiento|fuga|plomer|electricist)")),
    ("pantallas", re.compile(r"\bpantalla")),
    ("licencias", re.compile(r"\b(licencia|comision|consejo)")),
]
_NEGATIVA = re.compile(r"^(no|nop|nel|nada|tampoco|negativo|ninguno|aun no|todavia no)\b")
_AFIRMATIVA = re.compile(r"^(si|sip|claro|correcto|afirmativo|asi es|simon|ok|exacto|ya)\b")
# Un saludo al principio («hola, quiero apartar un aula») no debe tapar lo que sigue.
_SALUDO = re.compile(r"^((hola+|holi|hey|oye|saludos|que tal|buen dia|buenos dias|buenas( (tardes|noches))?)\b\s*)+")
_TEMA_CANCELAR = re.compile(r"\b(cancel|anul|quit|baja)")
_TEMA_ESTADO = re.compile(r"\b(estado|como va|ver|veo|consult|aprob|seguimiento)")
_TEMA_PEDIR = re.compile(r"\b(pedir|pido|solicit|reserv|apart|sacar|tramit|como)")


@dataclass
class Estado:
    """Lo que el bot recuerda de una conversación."""

    servicio: str | None = None  # el servicio de PSI del que se habla
    pregunta_pendiente: str | None = None  # qué preguntó el bot en el turno anterior
    paso: int = 0  # en qué paso va el diagnóstico de inicio de sesión (0 = ninguno)
    intencion_pendiente: str | None = None  # la intención que espera el dato pedido
    ultima_intencion: str | None = None
    turnos: int = 0


@dataclass
class Respuesta:
    intencion: str
    confianza: float
    texto: str
    atendido: bool  # True si fue una duda de PSI que el bot contestó


def respuesta_corta(texto: str) -> str | None:
    """'si' o 'no' si el texto (normalizado) es una respuesta corta; si no, None."""
    if len(texto.split()) > PALABRAS_RESPUESTA_CORTA:
        return None
    if _NEGATIVA.search(texto):
        return "no"
    if _AFIRMATIVA.search(texto):
        return "si"
    return None


def detectar_servicio(texto: str) -> str | None:
    for servicio, patron in _SERVICIOS:
        if patron.search(texto):
            return servicio
    return None


def quitar_saludo(texto: str) -> str:
    """El texto sin el saludo inicial, si después del saludo queda una frase con contenido."""
    resto = _SALUDO.sub("", texto).strip()
    return resto if len(resto.split()) >= 2 else texto


class Chatbot:
    def __init__(self, modelo, umbral: float, respuestas: dict, semilla: int | None = None):
        self.modelo = modelo
        self.umbral = umbral
        self.textos = respuestas
        self.azar = random.Random(semilla)

    @classmethod
    def cargar(cls, semilla: int | None = None) -> "Chatbot":
        config = json.loads((RAIZ / "models" / "config.json").read_text())
        modelo = joblib.load(RAIZ / "models" / f"{config['modelo']}.joblib")
        respuestas = json.loads((RAIZ / "src" / "respuestas.json").read_text())
        return cls(modelo, config["umbral"], respuestas, semilla)

    # --- utilidades de texto ------------------------------------------------------

    def _elegir(self, lista: list[str], **valores) -> str:
        """Una variante al azar, con sus huecos llenos ({crear}, {mis}, {opcion_a}...)."""
        return self.azar.choice(lista).format(**valores)

    def _di(self, intencion: str, servicio: str | None = None) -> str:
        datos = self.textos["servicios"][servicio] if servicio else {}
        return self._elegir(self.textos["intenciones"][intencion]["respuestas"], **datos)

    def _sistema(self, clave: str, **valores) -> str:
        return self._elegir(self.textos["sistema"][clave], **valores)

    def _pregunta(self, estado: Estado, clave: str, **valores) -> str:
        estado.pregunta_pendiente = clave
        return self._elegir(self.textos["preguntas"][clave], **valores)

    # --- clasificación ------------------------------------------------------------

    def clasificar(self, texto: str) -> list[tuple[str, float]]:
        """Todas las intenciones con su probabilidad, de mayor a menor."""
        probas = self.modelo.predict_proba([texto])[0]
        return sorted(zip(self.modelo.classes_, map(float, probas)), key=lambda p: -p[1])

    # --- turno --------------------------------------------------------------------

    def responder(self, estado: Estado, mensaje: str) -> Respuesta:
        estado.turnos += 1
        texto = normalizar(mensaje)  # procesar
        if not texto:
            return Respuesta("vacio", 0.0, self._sistema("vacio"), False)
        if mensaje.strip().lower() in COMANDO_REINICIO:
            return self._reiniciar(estado, 1.0)

        # Clasificar el contenido, no el saludo que lo acompaña.
        contenido = quitar_saludo(texto)
        ranking = self.clasificar(contenido)
        # El servicio se toma de cualquier mensaje: «¿cómo cancelo el aula?» ya lo dice.
        estado.servicio = detectar_servicio(contenido) or estado.servicio

        # Consultar contexto: si hay una pregunta pendiente, primero intentamos leer el
        # mensaje como su respuesta. Si no encaja, es un tema nuevo y se olvida la pregunta.
        if estado.pregunta_pendiente:
            contextual = self._responder_pendiente(estado, contenido, ranking)
            if contextual:
                return contextual
            estado.pregunta_pendiente = estado.intencion_pendiente = None
            estado.paso = 0

        intencion, confianza = ranking[0]  # decidir
        if confianza < self.umbral:
            # Confianza baja: si el mensaje nombra un servicio, preguntamos qué quiere de él
            # (aclaración). Si no entendimos nada, lo admitimos.
            if detectar_servicio(contenido):
                nombre = self.textos["servicios"][estado.servicio]["nombre"]
                return Respuesta("aclaracion", confianza, self._pregunta(estado, "tema", nombre=nombre), True)
            return Respuesta("fallback", confianza, self._sistema("fallback"), False)
        segunda, conf_segunda = ranking[1]
        if intencion in DOMINIO_PSI and segunda in DOMINIO_PSI and conf_segunda >= self.umbral and confianza - conf_segunda < MARGEN_ACLARACION:
            estado.pregunta_pendiente = "aclaracion"
            estado.intencion_pendiente = f"{intencion}|{segunda}"
            d = self.textos["descripciones"]
            return Respuesta(intencion, confianza, self._sistema("aclaracion", opcion_a=d[intencion], opcion_b=d[segunda]), True)
        if intencion == "reiniciar":
            return self._reiniciar(estado, confianza)
        return self._atender(estado, intencion, confianza)

    def _reiniciar(self, estado: Estado, confianza: float) -> Respuesta:
        estado.__init__()  # vuelve a los valores iniciales
        return Respuesta("reiniciar", confianza, self._di("reiniciar"), False)

    def _atender(self, estado: Estado, intencion: str, confianza: float) -> Respuesta:
        """La respuesta de una intención y, si falta un dato, la pregunta (actualizar estado)."""
        estado.ultima_intencion = intencion
        estado.pregunta_pendiente = estado.intencion_pendiente = None
        if intencion in SERVICIO_DE_INTENCION:
            estado.servicio = SERVICIO_DE_INTENCION[intencion]

        if intencion == "reservar_espacio":
            # Aula y auditorio tienen enlaces y reglas distintas: sin saber cuál, se pregunta.
            if estado.servicio not in ("aula", "auditorio"):
                return self._preguntar(estado, intencion, confianza, "servicio_espacio")
            texto = self._di(intencion, estado.servicio)
        elif intencion in ("estado_solicitud", "cancelar_solicitud"):
            # Cada servicio tiene su página «Mis …» y su regla de cancelación.
            if estado.servicio is None:
                return self._preguntar(estado, intencion, confianza, "servicio")
            texto = self._di(intencion, estado.servicio)
        elif intencion == "iniciar_sesion":
            estado.paso = 1
            texto = self._di(intencion) + "\n\n" + self._pregunta(estado, "sesion_pendiente")
        else:
            texto = self._di(intencion, SERVICIO_DE_INTENCION.get(intencion))
            if intencion == "despedida":
                estado.__init__()
        return Respuesta(intencion, confianza, texto, intencion in DOMINIO_PSI)

    def _preguntar(self, estado: Estado, intencion: str, confianza: float, clave: str) -> Respuesta:
        texto = self._pregunta(estado, clave)
        estado.intencion_pendiente = intencion
        return Respuesta(intencion, confianza, texto, True)

    def _responder_pendiente(self, estado: Estado, texto: str, ranking: list[tuple[str, float]]) -> Respuesta | None:
        """Interpreta el mensaje como respuesta a la pregunta pendiente; None si no lo es."""
        pendiente = estado.pregunta_pendiente
        corto = len(texto.split()) <= PALABRAS_RESPUESTA_CORTA
        servicio = detectar_servicio(texto)

        if pendiente in ("servicio_espacio", "servicio") and servicio and corto:
            if pendiente == "servicio_espacio" and servicio not in ("aula", "auditorio"):
                return None
            # El servicio ya quedó en el estado: se contesta la intención que lo esperaba.
            return self._atender(estado, estado.intencion_pendiente, 1.0)
        if pendiente == "tema" and corto:
            # Saben el servicio pero no qué quieren de él: pedirlo, ver su estado o cancelarlo.
            if _TEMA_CANCELAR.search(texto):
                return self._atender(estado, "cancelar_solicitud", 1.0)
            if _TEMA_ESTADO.search(texto):
                return self._atender(estado, "estado_solicitud", 1.0)
            if _TEMA_PEDIR.search(texto):
                return self._atender(estado, INTENCION_DE_SERVICIO[estado.servicio], 1.0)
        if pendiente == "aclaracion" and ranking[0][0] in estado.intencion_pendiente.split("|"):
            return self._atender(estado, ranking[0][0], 1.0)
        if pendiente and pendiente.startswith("sesion_"):
            corta = respuesta_corta(texto)
            if corta:
                return self._diagnosticar_sesion(estado, corta)
        return None

    def _diagnosticar_sesion(self, estado: Estado, corta: str) -> Respuesta:
        """El diagnóstico de «no puedo entrar», un paso por respuesta (el slot `paso`)."""
        # Lo decide el contexto, no el modelo: por eso la confianza es 1.
        contexto = lambda t: Respuesta("iniciar_sesion", 1.0, t, True)  # noqa: E731
        if estado.paso == 1:  # ¿cuenta pendiente?
            if corta == "si":
                return self._atender(estado, "cuenta_pendiente", 1.0)
            estado.paso = 2
            return contexto(self._pregunta(estado, "sesion_correo"))
        if estado.paso == 2:  # ¿correo institucional?
            if corta == "no":
                estado.paso, estado.pregunta_pendiente = 0, None
                return contexto(self._sistema("sesion_correo_no"))
            estado.paso = 3
            return contexto(self._pregunta(estado, "sesion_eliminada"))
        # Paso 3: ¿sale «Tu cuenta ya no tiene acceso»?
        estado.paso, estado.pregunta_pendiente = 0, None
        return contexto(self._sistema("sesion_eliminada_si" if corta == "si" else "sesion_sin_causa"))
