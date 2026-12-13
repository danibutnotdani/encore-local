"""Gestor de diálogo: clasificador + contexto de varios turnos + respuestas.

Flujo de cada turno (Encore.responder):
  recibir -> procesar -> clasificar -> consultar contexto -> decidir -> mostrar -> actualizar estado

El contexto es una máquina de estados sencilla con tres slots:
- servicio: de qué servicio de PSI se habla (aula, auditorio, estacionamiento...);
- pregunta_pendiente: lo que el bot preguntó en el turno anterior;
- paso: en qué paso va el diagnóstico de "no puedo entrar".
Así «aula», «sí» o «¿y cómo la cancelo?» se entienden por lo que ya se dijo, aunque por sí
solos no le digan nada al clasificador.

Las intenciones de acción («apártame el aula 3 el lunes») no se contestan con texto: se elige
la herramienta de PSI que la hace y se piden sus datos uno por turno (slots `accion` y `datos`).
Una acción solo se toma con confianza ≥ umbral_accion; por debajo, o si el mensaje pide varias
acciones a la vez, se cede al agente completo de Encore.
"""

import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

import joblib

from src.preprocesamiento import normalizar

RAIZ = Path(__file__).resolve().parent.parent

# Las intenciones que son dudas de uso de PSI y que el bot sabe contestar. Saludo,
# despedida, reinicio, fuera de dominio y acciones o datos propios no lo son: PSI las
# deja pasar al agente completo (atendido = False).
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

# La duda del mismo tema de cada acción: «aparta el aula y dime cómo se reserva» pide una sola cosa.
DUDA_DE_ACCION = {
    "accion_reservar_aula": "reservar_espacio",
    "accion_reservar_auditorio": "reservar_espacio",
    "accion_solicitar_computo": "soporte_computo",
    "accion_solicitar_mantenimiento": "mantenimiento",
    "accion_solicitar_estacionamiento": "estacionamiento",
    "accion_ver_solicitudes": "estado_solicitud",
    "accion_marcar_avisos": "notificaciones",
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
# Léxico de respaldo: cuando el clasificador duda, una palabra inconfundible del mensaje basta para saber de
# qué servicio habla («hay ratas en el almacén»: mantenimiento). Va del servicio más específico al más general,
# porque «el proyector del auditorio» es de cómputo aunque nombre un espacio.
_LEXICO = [
    ("mantenimiento", re.compile(
        r"\b(mantenimiento|fuga|plomer|electricist|gotera|gote|tuberi|drenaje|cano\b|sanitari|wc\b|lavabo|regadera|"
        r"boiler|calentador|aire acondicionado|ventilador|foco|lampara|apagador|enchufe|contacto de luz|chapa|"
        r"cerradura|bisagra|manija|ventana|vidrio|persiana|cortina|plafon|techo|pared|humedad|azulejo|piso\b|"
        r"pintura|pinten|pintar (la|el|las|los|mi)|mueble|silla|plaga|rata|raton(es)?\b|cucaracha|hormiga|extintor|elevador|escalera|basura|inund|"
        r"filtra|huele|apesta|refrigerador|bebedero|azotea|registro roto)")),
    ("computo", re.compile(
        r"\b(computo|computadora|compu\b|pc\b|laptop|impresora|escaner|monitor|teclado|mouse|internet|wifi|red\b|"
        r"inalambric|outlook|correo instituc|word\b|excel|office|power ?point|software|programa\b|instal|virus|"
        r"servidor|vpn|proyector|ca[nñ]on\b|usb|disco duro|bateria|actualizacion|antivirus|carpeta compartida|"
        r"bocina|intranet|audifono|microfono de mi)")),
    ("estacionamiento", re.compile(r"\b(estacionami|sticker|engomado|tarjeton|pluma|placa)")),
    ("vehiculo", re.compile(r"\b(vehicul|camioneta|\bvan\b|chofer|conductor|transporte oficial|salida de campo)")),
    ("pantallas", re.compile(r"\b(pantalla|teles?\b|televisi|cartel|poster|anuncio)")),
    ("licencias", re.compile(r"\b(licencia|comision|consejo|estancia|sabatic|congreso)")),
    ("auditorio", re.compile(r"\bauditori")),
    ("aula", re.compile(r"\b(aula|salon)")),
]
# Con confianza baja, esto delata una pregunta por sus propios datos: la contesta el agente con la cuenta.
_DATO_PROPIO = re.compile(r"\b(quien|por que|cuando|cuanto llevo|que (me|le) (contest|respond|dij)|comentario|observacion|respuesta)\b.*\bmis?\b|\bmis?\b.*\b(quien|por que|comentario|observacion|respuesta)\b")
_TEMA_ESTADO_FUERTE = re.compile(r"\b(estado|como va|en que va|ya (me )?(aprob|autoriz|atend|contest|respond)|seguimiento|avance)")
# Intenciones que piden datos de la cuenta: con confianza baja se ceden en lugar de pedir aclaración.
PIDEN_DATOS = {"accion_o_dato_propio", "accion_ver_solicitudes"}


# Datos de una acción que se reconocen en el mensaje que la pide (sobre el texto original, sin distinguir mayúsculas).
_DIA = (r"(?:pasado mañana|hoy|mañana|(?:el\s+)?(?:pr[oó]ximo\s+)?(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)"
        r"(?:\s+\d{1,2})?|(?:el\s+)?\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre))")
_HORA = r"(?:de\s+\d{1,2}(?::\d{2})?\s+a\s+\d{1,2}(?::\d{2})?|a\s+las\s+\d{1,2}(?::\d{2})?|en\s+la\s+(?:mañana|tarde|noche))"
_EXTRACTORES = {
    "Aula": re.compile(r"\b(?:aula|sal[oó]n)\s+(?:n[uú]mero\s+)?(\d{1,2})\b", re.IGNORECASE),
    "Tipo de evento": re.compile(r"\b(clase|curso|seminario|taller|conferencia|examen|junta|reuni[oó]n|asesor[ií]a|coloquio|defensa|plática|ceremonia)\b", re.IGNORECASE),
    "Periodo": re.compile(rf"\b({_DIA})", re.IGNORECASE),
    "Horario": re.compile(rf"\b({_HORA})", re.IGNORECASE),
    "Placa": re.compile(r"\bplacas?\s+([A-Z0-9][A-Z0-9-]{4,8})\b", re.IGNORECASE),
    "Descripción": re.compile(r"\bporque\s+(.{6,})$", re.IGNORECASE),
}


def extraer_datos(mensaje: str, campos: list) -> dict[str, str]:
    """Los campos de la acción que el mensaje ya trae, en el orden del formulario."""
    datos: dict[str, str] = {}
    for campo, _ in campos:
        if campo == "Fecha y horario":
            partes = [m.group(1) for patron in (_EXTRACTORES["Periodo"], _EXTRACTORES["Horario"]) if (m := patron.search(mensaje))]
            if partes:
                datos[campo] = " ".join(partes)
        elif campo in _EXTRACTORES and (m := _EXTRACTORES[campo].search(mensaje)):
            valor = m.group(1).strip().rstrip(".")
            datos[campo] = f"Aula {valor}" if campo == "Aula" else valor
    return datos


def _siguiente_campo(campos: list, datos: dict) -> tuple[str, str]:
    """El primer campo que falta y su pregunta."""
    return next(c for c in campos if c[0] not in datos)


def servicio_por_lexico(texto: str) -> str | None:
    """El servicio que delata una palabra del léxico de respaldo (texto normalizado), o None."""
    for servicio, patron in _LEXICO:
        if patron.search(texto):
            return servicio
    return None


_NEGATIVA = re.compile(r"^(no|nop|nel|nada|tampoco|negativo|ninguno|aun no|todavia no)\b")
_AFIRMATIVA = re.compile(r"^(si|sip|claro|correcto|afirmativo|asi es|simon|ok|exacto|ya)\b")
# Un saludo al principio («hola, quiero apartar un aula») no debe tapar lo que sigue.
_SALUDO = re.compile(r"^((hola+|holi|hey|oye|saludos|que tal|buen dia|buenos dias|buenas( (tardes|noches))?)\b\s*)+")
_TEMA_CANCELAR = re.compile(r"\b(cancel|anul|quit|baja|liber|deshac|echo para atras|retir)")
# Por debajo de esta confianza, una duda de servicio que el léxico contradice cede ante el léxico. Fijado a mano.
CONFIANZA_DUDOSA = 0.75
_TEMA_ESTADO = re.compile(r"\b(estado|como va|ver|veo|consult|aprob|seguimiento)")
_TEMA_PEDIR = re.compile(r"\b(pedir|pido|solicit|reserv|apart|sacar|tramit|como)")
# Mientras se piden los datos de una acción, esto la abandona.
_CANCELAR_ACCION = re.compile(r"^(cancela|cancelalo|olvidalo|olvida|dejalo|mejor no|ya no)\b")
# Separadores de un mensaje que pide varias cosas («aparta el aula y abre mis avisos»). Se
# aplican al mensaje original, porque normalizar borra la puntuación. El punto separa solo al
# final de una frase, para no partir «10.30».
_SEPARADORES = re.compile(r"\s*(?:[,;]|[.?!](?=\s|$)|\by\b|\btambi[eé]n\b|\badem[aá]s\b|\bluego\b|\bdespu[eé]s\b)\s*", re.IGNORECASE)


@dataclass
class Estado:
    """Lo que el bot recuerda de una conversación."""

    servicio: str | None = None  # el servicio de PSI del que se habla
    pregunta_pendiente: str | None = None  # qué preguntó el bot en el turno anterior
    paso: int = 0  # en qué paso va el diagnóstico de inicio de sesión (0 = ninguno)
    intencion_pendiente: str | None = None  # la intención que espera el dato pedido
    ultima_intencion: str | None = None
    turnos: int = 0
    accion: str | None = None  # la acción cuyos datos se están pidiendo
    datos: dict[str, str] = field(default_factory=dict)  # los datos ya contestados


@dataclass
class Respuesta:
    intencion: str
    confianza: float
    texto: str
    atendido: bool  # True si fue una duda de PSI que el bot contestó
    varias: bool = False  # True si el mensaje pide más de una acción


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


class Encore:
    """Encore local: el clasificador de intenciones con su diálogo, sin modelo de lenguaje."""

    def __init__(self, modelo, umbral: float, respuestas: dict, semilla: int | None = None, umbral_accion: float = 1.0):
        self.modelo = modelo
        self.umbral = umbral
        self.umbral_accion = umbral_accion
        self.textos = respuestas
        self.acciones = respuestas["acciones"]
        self.azar = random.Random(semilla)

    @classmethod
    def cargar(cls, semilla: int | None = None) -> "Encore":
        config = json.loads((RAIZ / "models" / "config.json").read_text())
        modelo = joblib.load(RAIZ / "models" / f"{config['modelo']}.joblib")
        respuestas = json.loads((RAIZ / "src" / "respuestas.json").read_text())
        return cls(modelo, config["umbral"], respuestas, semilla, config["umbral_accion"])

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
        intencion, confianza = ranking[0]

        # Varias acciones en un mensaje: el camino corto hace una sola, así que se cede entero.
        if self.contar_acciones(mensaje) >= 2:
            estado.accion, estado.datos = None, {}
            return Respuesta(intencion, confianza, self._sistema("varias"), False, varias=True)

        # Se están pidiendo los datos de una acción: el mensaje es el dato, salvo que la
        # abandone, reinicie, se despida o pida otra acción con confianza.
        if estado.accion:
            continua = self._continuar_accion(estado, mensaje, texto, intencion, confianza)
            if continua:
                return continua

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

        # decidir
        if confianza < self.umbral:
            # Confianza baja que apunta a sus propios datos («¿quién atendió mi reporte?»): eso lo contesta el
            # agente con la cuenta; preguntarle «¿pedir, ver o cancelar?» no le serviría.
            if {i for i, _ in ranking[:2]} & PIDEN_DATOS or _DATO_PROPIO.search(contenido):
                return self._atender(estado, "accion_o_dato_propio", confianza)
            respaldo = self._por_lexico(estado, contenido, confianza)
            if respaldo:
                return respaldo
            # Si el mensaje nombra un espacio, preguntamos qué quiere de él (aclaración).
            # Si no entendimos nada, lo admitimos.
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
        if intencion in self.acciones:
            if confianza < self.umbral_accion:
                # Acción dudosa: no se arriesga una herramienta equivocada; la decide el agente completo.
                return self._atender(estado, "accion_o_dato_propio", confianza)
            return self._empezar_accion(estado, intencion, confianza, mensaje)
        # Una duda de servicio que apenas pasa el umbral y que el léxico contradice («el ventilador no gira»
        # como cómputo, «cómo libero el aula» como reservar): manda la palabra inconfundible.
        if confianza < CONFIANZA_DUDOSA and (intencion in SERVICIO_DE_INTENCION or intencion == "reservar_espacio"):
            lexico = servicio_por_lexico(contenido)
            propio = SERVICIO_DE_INTENCION.get(intencion)
            otro_servicio = lexico is not None and lexico != propio and not (intencion == "reservar_espacio" and lexico in ("aula", "auditorio"))
            if otro_servicio or _TEMA_CANCELAR.search(contenido):
                respaldo = self._por_lexico(estado, contenido, confianza)
                if respaldo:
                    return respaldo
        return self._atender(estado, intencion, confianza)

    def _por_lexico(self, estado: Estado, contenido: str, confianza: float) -> Respuesta | None:
        """Léxico de respaldo: una palabra inconfundible dice el servicio; el verbo, si es su estado o
        cancelarlo. Para aula y auditorio sin más pistas no contesta: ahí «cómo pedirlo» no basta."""
        lexico = servicio_por_lexico(contenido)
        if not lexico:
            return None
        estado.servicio = lexico
        if _TEMA_CANCELAR.search(contenido):
            return self._atender(estado, "cancelar_solicitud", confianza)
        if _TEMA_ESTADO_FUERTE.search(contenido):
            return self._atender(estado, "estado_solicitud", confianza)
        if lexico in ("aula", "auditorio"):
            return None
        return self._atender(estado, INTENCION_DE_SERVICIO[lexico], confianza)

    # --- acciones -----------------------------------------------------------------

    def contar_acciones(self, mensaje: str) -> int:
        """Cuántas cosas distintas pide el mensaje si una es acción; 0 si ninguna parte es acción.

        Cada parte se clasifica por separado. Cuenta cada acción confiable y cada duda confiable de
        PSI que no sea la del mismo tema de una de esas acciones: «aparta el aula, ábreme avisos» son
        dos (la segunda parte sale como duda de avisos), «aparta el aula y dime cómo se reserva» una.
        """
        partes = [p for p in map(normalizar, _SEPARADORES.split(mensaje)) if len(p.split()) >= 2]
        if len(partes) < 2:
            return 0
        pedidos = [self.clasificar(parte)[0] for parte in partes]
        acciones = {i for i, c in pedidos if i in self.acciones and c >= self.umbral_accion}
        if not acciones:
            return 0
        dudas = {i for i, c in pedidos if i in DOMINIO_PSI and c >= self.umbral} - {DUDA_DE_ACCION.get(a) for a in acciones}
        return len(acciones | dudas)

    def _empezar_accion(self, estado: Estado, accion: str, confianza: float, mensaje: str = "") -> Respuesta:
        datos = self.acciones[accion]
        # Lo que el mismo mensaje ya trae («apártame el aula 3 el lunes») no se vuelve a preguntar.
        estado.accion, estado.datos = accion, extraer_datos(mensaje, datos["campos"])
        estado.pregunta_pendiente = estado.intencion_pendiente = None
        estado.ultima_intencion = accion
        texto = self._elegir(self.textos["intenciones"][accion]["respuestas"], **datos)
        if not datos["campos"]:
            estado.accion = None  # no pide datos: PSI la hace directo
            return Respuesta(accion, confianza, texto, False)
        if estado.datos:
            texto += "\n\nYa tengo: " + "; ".join(f"{campo.lower()}, {valor}" for campo, valor in estado.datos.items()) + "."
        return Respuesta(accion, confianza, f"{texto}\n\n{_siguiente_campo(datos['campos'], estado.datos)[1]}", False)

    def _continuar_accion(self, estado: Estado, mensaje: str, texto: str, intencion: str, confianza: float) -> Respuesta | None:
        """Guarda el mensaje como el dato que falta y pide el siguiente; None si es otro tema."""
        accion = self.acciones[estado.accion]
        if _CANCELAR_ACCION.search(texto):
            estado.accion, estado.datos = None, {}
            return Respuesta(estado.ultima_intencion, 1.0, self._sistema("accion_cancelada", nombre=accion["nombre"]), False)
        otra_accion = intencion in self.acciones and intencion != estado.accion and confianza >= self.umbral_accion
        if otra_accion or (intencion in ("reiniciar", "despedida") and confianza >= self.umbral):
            estado.accion, estado.datos = None, {}
            return None
        campos = accion["campos"]
        estado.datos[_siguiente_campo(campos, estado.datos)[0]] = mensaje.strip()
        # Lo decide el contexto, no el modelo: por eso la confianza es 1.
        if len(estado.datos) < len(campos):
            return Respuesta(estado.accion, 1.0, _siguiente_campo(campos, estado.datos)[1], False)
        resumen = "\n".join(f"- {campo}: {estado.datos[campo]}" for campo, _ in campos)
        lista = Respuesta(estado.accion, 1.0, self._sistema("accion_lista", nombre=accion["nombre"], resumen=resumen), False)
        estado.accion, estado.datos = None, {}
        return lista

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
