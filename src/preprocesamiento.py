"""Preprocesamiento de texto y construcción del Pipeline de clasificación.

Todo el texto pasa por las mismas funciones en entrenamiento y en inferencia porque
viven DENTRO del Pipeline de scikit-learn: joblib guarda el Pipeline completo y, al
cargarlo, el chatbot no puede preprocesar de otra manera por accidente.
"""

import re
import unicodedata

from nltk.stem.snowball import SnowballStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline

# Lista propia, tomada de las palabras vacías de NLTK para español, pero SIN negaciones
# ni palabras como "sin", "nada" o "ya": en soporte "no conecta" y "conecta" son cosas
# distintas, y "sin internet" es justo el síntoma. Está escrita sin acentos porque se
# aplica después de normalizar. Ser explícita también evita descargar corpus de NLTK.
STOPWORDS = frozenset(
    """
    a al algo algunas algunos ante antes como con contra cual cuando de del desde donde
    durante e el ella ellas ellos en entre era eramos eran es esa esas ese eso esos esta
    estas este esto estos fue fueron ha han hasta hay la las le les lo los me mi mis mucho
    muy nos o os otra otro para pero poco por porque que quien se sea ser si sobre son su
    sus te ti tu tus un una uno unos y yo usted ustedes
    """.split()
)

_stemmer = SnowballStemmer("spanish")

# Las IP y los códigos de error se conservan como tokens: "169.254" o "dns_probe" son
# pistas fuertes. Por eso la limpieza deja dígitos, puntos y guiones bajos.
_NO_PERMITIDOS = re.compile(r"[^a-z0-9ñ._\s]")
_ESPACIOS = re.compile(r"\s+")
_TOKEN = re.compile(r"[a-z0-9ñ._]+")


def normalizar(texto: str) -> str:
    """Minúsculas, sin acentos (conservando la ñ) y sin signos de puntuación."""
    texto = texto.lower().replace("ñ", "\0")
    # NFD separa la letra de su acento; quitamos las marcas combinantes (categoría Mn).
    texto = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    texto = texto.replace("\0", "ñ").replace("-", " ")
    texto = _NO_PERMITIDOS.sub(" ", texto)
    # Un punto al final de una palabra es puntuación, no parte de una IP.
    texto = re.sub(r"\.(?=\s|$)", " ", texto)
    return _ESPACIOS.sub(" ", texto).strip()


def tokenizar(texto: str) -> list[str]:
    """Tokens del texto YA normalizado, sin palabras vacías."""
    return [t for t in _TOKEN.findall(texto) if t not in STOPWORDS]


def raices(texto: str) -> list[str]:
    """Tokens reducidos a su raíz con Snowball: 'conecta', 'conectarme' y 'conecté' -> 'conect'."""
    return [_stemmer.stem(t) for t in tokenizar(texto)]


def construir_pipeline(clasificador) -> Pipeline:
    """El Pipeline completo: texto crudo -> rasgos TF-IDF -> clasificador.

    Dos vistas del mismo texto, unidas:
    - palabras (raíces) en unigramas y bigramas: captan el significado ("no conecta");
    - caracteres de 3 a 5 dentro de cada palabra: toleran faltas de ortografía
      ("contraseña", "contrasena", "contraseñia" comparten casi todos sus trigramas).
    """
    palabras = TfidfVectorizer(
        preprocessor=normalizar,
        tokenizer=raices,
        token_pattern=None,  # usamos nuestro tokenizador, no la regex por defecto
        lowercase=False,  # normalizar ya lo hizo
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    caracteres = TfidfVectorizer(
        preprocessor=normalizar,
        analyzer="char_wb",
        ngram_range=(3, 5),
        sublinear_tf=True,
    )
    return Pipeline(
        [
            ("rasgos", FeatureUnion([("palabras", palabras), ("caracteres", caracteres)])),
            ("clasificador", clasificador),
        ]
    )
