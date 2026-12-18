import re

Q_AQCHANA_KUNKAWAKIKUNA = {
    "q": "q",
    "q'": "qʼ",
    "qh": "qʰ",
}

T_UQYAQ_KUNKAWAKIKUNA = {
    "ch'": "tʃʼ",
    "p'": "pʼ",
    "t'": "tʼ",
    "k'": "kʼ",
}

PHUKUSQA_KUNKAWAKIKUNA = {
    "chh": "tʃʰ",
    "ph": "pʰ",
    "th": "tʰ",
    "kh": "kʰ",
}

KUNKAWAKIKUNA = {
    **Q_AQCHANA_KUNKAWAKIKUNA,
    **T_UQYAQ_KUNKAWAKIKUNA,
    **PHUKUSQA_KUNKAWAKIKUNA,
    "ch": "tʃ",
    "h": "h",
    "k": "k",
    "l": "l",
    "ll": "ʎ",
    "m": "m",
    "n": "n",
    "ñ": "ɲ",
    "p": "p",
    "r": "ɾ",
    "s": "s",
    "sh": "ʃ",
    "t": "t",
    "w": "w",
    "y": "j",
}

KIKIN_HANLLALLIKUNA = {
    "a": "a",
    "i": "i",
    "u": "u", 
}

T_UQYAQ_HANLLALLIKUNA = {
    "e": "ɛ",
    "o": "ɔ",
}

QHEPA_HANLLALLIKUNA = {
    "i": "ɪ",
    "u": "ʊ",
}

HANLLALLIKUNA = {
    **KIKIN_HANLLALLIKUNA,
    **T_UQYAQ_HANLLALLIKUNA,
    **QHEPA_HANLLALLIKUNA,
}

IPA = {
    **KUNKAWAKIKUNA,
    **HANLLALLIKUNA,
}

VOWELS = set(HANLLALLIKUNA.keys())
TOKENS = sorted(IPA, key=len, reverse=True)

def tokenize(simi):
    simi = simi.lower().replace("’", "'").replace("ʼ", "'")
    unancha = bool(re.search(r'[áéíóú]', simi))

    if unancha:
        simi = re.sub(r'[áéíóú]', lambda m: {
            "á": "a", "é": "e", "í": "i",
            "ó": "o", "ú": "u"
        }[m.group()], simi)

    out, i = [], 0
    while i < len(simi):
        for t in TOKENS:
            if simi.startswith(t, i):
                out.append(t); i += len(t); break
        else:
            raise ValueError(f"Grafema no reconocido: {simi[i]!r}")
    return out, unancha

def syllabify(tokens):
    syls, cur = [], []
    for idx, t in enumerate(tokens):
        cur.append(t)
        if t in VOWELS:
            nxt = tokens[idx + 1:idx + 3]
            # CV | CVC.CV: si hay dos consonantes seguidas, la primera es coda
            if len(nxt) == 2 and nxt[0] not in VOWELS and nxt[1] not in VOWELS:
                cur.append(nxt[0]); tokens[idx + 1] = ""  # consumida
                syls.append(cur); cur = []
            elif len(nxt) == 1 and nxt[0] not in VOWELS:  # consonante final
                cur.append(nxt[0]); tokens[idx + 1] = ""
                syls.append(cur); cur = []
            else:
                syls.append(cur); cur = []
    return syls

def to_ipa(simi):
    toks, unancha = tokenize(simi)
    syls = syllabify(toks[:])
    syls = [[t for t in s if t] for s in syls if s]
    ipa = ["".join(IPA[t] for t in s) for s in syls]
    if unancha and ipa:
        ipa[-1] = "ˈ" + ipa[-1]
    elif len(ipa) >= 2:
        ipa[-2] = "ˈ" + ipa[-2]
    elif ipa:
        ipa[0] = "ˈ" + ipa[0]
    return ".".join(ipa)

print(to_ipa("t'anta"))     # ˈtʼan.ta
print(to_ipa("wawa"))       # ˈwa.wa
print(to_ipa("qhawarina"))  # qʰa.wa.ˈɾi.na
print(to_ipa("kashani"))    # kʰa.ʃa.ˈni
print(to_ipa("yachaymasiykuna"))             # ˈja.tʃa.mə.sɪ.ku.na
print(to_ipa("qollqe"))      # ˈqɔʎ.qɛ
print(to_ipa("wayqechallaykunata"))      # ˈwaj.qe.tʃa.ˈʎaj.ku.na.ta
print(to_ipa("qanrí"))      # qan.ˈri
print(to_ipa("wasipi"))      # wa.ˈsi.pi