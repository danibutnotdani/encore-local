"""Prueba de uso: corre un banco de frases (data/usoN.csv) por el diálogo completo de Encore local.

    python -m src.probar_uso data/uso11.csv

Cada frase sale correcta (su intención, o la acción y la duda del mismo tema), cedida al agente completo
(no entendió, o la tomó como dato propio: en PSI la contesta el agente con la cuenta) o equivocada (contestó
otra cosa). Se omiten las frases que ya estén en entrenamiento o en prueba.
"""
import sys

import pandas as pd

sys.path.insert(0, ".")
from src.dialogo import Encore, Estado, DUDA_DE_ACCION
from src.preprocesamiento import normalizar
banco = pd.read_csv(sys.argv[1])
vistos = set(pd.read_csv("data/train.csv").texto.map(normalizar)) | set(pd.read_csv("data/test.csv").texto.map(normalizar))
omitidas = banco.texto.map(normalizar).isin(vistos).sum()
banco = banco[~banco.texto.map(normalizar).isin(vistos)]
e = Encore.cargar(semilla=1)
cedidas, malas = [], []
for t, esp in zip(banco.texto, banco.intencion):
    r = e.responder(Estado(), t)
    got = r.intencion
    if got == esp or any({got, esp} == {a, d} for a, d in DUDA_DE_ACCION.items()) or (got == "aclaracion" and esp in ("estado_solicitud", "reservar_espacio", "cancelar_solicitud", "accion_o_dato_propio")):
        continue
    (cedidas if got in ("fallback", "accion_o_dato_propio") or (got == "aclaracion") else malas).append((t, esp, got, round(r.confianza, 2)))
n = len(banco)
print(f"{sys.argv[1]}: {n} frases ({omitidas} omitidas por estar en el dataset)")
print(f"  correctas {n-len(cedidas)-len(malas)} ({(n-len(cedidas)-len(malas))/n:.1%}) | cedidas al agente {len(cedidas)} ({len(cedidas)/n:.1%}) | EQUIVOCADAS {len(malas)} ({len(malas)/n:.1%})")
for g in malas: print(f"  MAL  «{g[0]}» esperada={g[1]} obtuvo={g[2]} ({g[3]})")
for g in cedidas: print(f"  cede «{g[0]}» esperada={g[1]} obtuvo={g[2]} ({g[3]})")
