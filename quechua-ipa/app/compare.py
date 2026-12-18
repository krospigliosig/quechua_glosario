"""Comparación IPA esperado vs. detectado, a nivel de fonema y con costos ponderados."""
import re

MODIFICADORES = "ʰʼʲʷː"
_TOKEN = re.compile(rf"(?:tʃ|dʒ|.)[{MODIFICADORES}]*")

# Umbrales de feedback (calíbralos con grabaciones reales)
UMBRAL_APROBADO = 0.70
UMBRAL_EXCELENTE = 0.90
UMBRAL_CASI = 0.50

# Equivalencias de símbolos que el reconocedor y tu conversor pueden escribir distinto
EQUIV = {
    "ɛ": "e", "ɔ": "o", "ɪ": "i", "ʊ": "u",      # variantes laxas / de q
    "ɾ": "r", "ɹ": "r", "ɽ": "r",
    "ʁ": "q", "χ": "q", "ɢ": "q",                # uvulares
    "ə": "a", "ɐ": "a", "ɑ": "a", "æ": "a",
    "ʝ": "j", "ɦ": "h", "ʋ": "w",
}

# Sustituciones "casi correctas": costo entre 0 (igual) y 1 (totalmente distinto)
CERCANOS = {
    frozenset(p): c for p, c in [
        (("i", "e"), 0.35), (("u", "o"), 0.35),
        (("k", "q"), 0.50), (("l", "ʎ"), 0.50), (("n", "ɲ"), 0.50),
        (("s", "ʃ"), 0.50), (("tʃ", "ʃ"), 0.50), (("j", "ʎ"), 0.50),
        (("p", "b"), 0.40), (("t", "d"), 0.40), (("k", "g"), 0.40),
        (("w", "v"), 0.30),
    ]
}
COSTO_MODIFICADOR = 0.25   # misma base, distinta aspiración/eyectiva


def tokenizar(ipa: str) -> list[str]:
    """Separa en fonemas: 'tʃʼ' o 'qʰ' cuentan como UNO. Ignora acento, puntos y espacios."""
    ipa = ipa.replace("'", "ʼ").replace("’", "ʼ")
    limpio = re.sub(r"[ˈˌ.\s͡‿]", "", ipa)
    return _TOKEN.findall(limpio)


def _descomponer(tok: str):
    base = re.sub(f"[{MODIFICADORES}]", "", tok)
    mods = frozenset(c for c in tok if c in "ʰʼ")
    return EQUIV.get(base, base), mods


def _costo(a, b) -> float:
    (ba, ma), (bb, mb) = a, b
    if ba == bb:
        return 0.0 if ma == mb else COSTO_MODIFICADOR
    return CERCANOS.get(frozenset((ba, bb)), 1.0)


def alinear(ref: list[str], det: list[str]):
    R = [_descomponer(t) for t in ref]
    D = [_descomponer(t) for t in det]
    n, m = len(R), len(D)
    d = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        d[i][0] = float(i)
    for j in range(1, m + 1):
        d[0][j] = float(j)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1,
                          d[i][j - 1] + 1,
                          d[i - 1][j - 1] + _costo(R[i - 1], D[j - 1]))
    pares, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and abs(d[i][j] - (d[i-1][j-1] + _costo(R[i-1], D[j-1]))) < 1e-9:
            pares.append((ref[i-1], det[j-1], _costo(R[i-1], D[j-1]))); i -= 1; j -= 1
        elif i > 0 and abs(d[i][j] - (d[i-1][j] + 1)) < 1e-9:
            pares.append((ref[i-1], None, 1.0)); i -= 1
        else:
            pares.append((None, det[j-1], 1.0)); j -= 1
    pares.reverse()
    return d[n][m], pares


def _estado(r, dt, costo) -> str:
    if r is None:
        return "sobra"
    if dt is None:
        return "falta"
    if costo == 0:
        return "ok"
    return "aprox" if costo < 1 else "sub"


def _mensaje(r, dt, estado) -> str | None:
    if estado == "sub":
        return f"Se esperaba /{r}/ pero se oyó /{dt}/."
    if estado == "aprox":
        if "ʰ" in r and "ʰ" not in dt:
            return f"Marca la aspiración de /{r}/ (el reconocedor no siempre la distingue)."
        if "ʼ" in r and "ʼ" not in dt:
            return f"Marca la eyectiva de /{r}/ (el reconocedor no siempre la distingue)."
        return f"/{dt}/ se parece a /{r}/, pero no es exacto."
    if estado == "falta":
        return f"Falta el sonido /{r}/."
    if estado == "sobra":
        return f"Sobra un sonido /{dt}/."
    return None


def comparar(ipa_esperado: str, ipa_detectado: str) -> dict:
    ref, det = tokenizar(ipa_esperado), tokenizar(ipa_detectado)
    if not det:
        return {"puntaje": 0.0, "aprobado": False, "veredicto": "sin_voz",
                "resumen": "No se detectó voz. Acércate al micrófono e inténtalo de nuevo.",
                "alineacion": [{"esperado": r, "detectado": None, "estado": "falta"} for r in ref],
                "mensajes": []}
    dist, pares = alinear(ref, det)
    puntaje = max(0.0, 1.0 - dist / max(len(ref), len(det), 1))

    alineacion, mensajes = [], []
    for r, dt, c in pares:
        est = _estado(r, dt, c)
        alineacion.append({"esperado": r, "detectado": dt, "estado": est})
        msg = _mensaje(r, dt, est)
        if msg:
            mensajes.append(msg)

    if puntaje >= UMBRAL_EXCELENTE:
        veredicto, resumen = "excelente", "¡Muy bien! Tu pronunciación coincide."
    elif puntaje >= UMBRAL_APROBADO:
        veredicto, resumen = "bien", "Bien: se entiende, con detalles por pulir."
    elif puntaje >= UMBRAL_CASI:
        veredicto, resumen = "casi", "Casi. Escucha de nuevo y repite."
    else:
        veredicto, resumen = "repite", "Aún no coincide. Inténtalo otra vez, más despacio."

    return {"puntaje": round(puntaje, 3), "aprobado": puntaje >= UMBRAL_APROBADO,
            "veredicto": veredicto, "resumen": resumen,
            "alineacion": alineacion, "mensajes": mensajes[:4]}
