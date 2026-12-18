"""Reconocimiento de fonemas (tu voice_to_ipa.py, sin grabar con sounddevice)."""
import os
import threading
import numpy as np

MODELO = os.getenv("ASR_MODEL", "facebook/wav2vec2-xlsr-53-espeak-cv-ft")
MODO_FALSO = os.getenv("ASR_FAKE") == "1"   # para probar la web sin descargar el modelo
SR = 16000

_processor = None
_model = None
_lock = threading.Lock()


def cargar():
    """Carga el modelo UNA vez, al iniciar el servidor."""
    global _processor, _model
    if MODO_FALSO or _model is not None:
        return
    from transformers import AutoModelForCTC, AutoProcessor
    _processor = AutoProcessor.from_pretrained(MODELO)
    _model = AutoModelForCTC.from_pretrained(MODELO).eval()


def recortar_silencio(audio: np.ndarray, sr: int = SR, margen_s: float = 0.15) -> np.ndarray:
    """Quita silencio al inicio y al final (energía RMS por tramos de 20 ms)."""
    paso = int(sr * 0.02)
    if audio.size < paso * 2:
        return audio
    n = audio.size // paso
    rms = np.sqrt((audio[: n * paso].reshape(n, paso) ** 2).mean(axis=1))
    if rms.max() < 1e-4:
        return audio
    activos = np.where(rms > 0.15 * rms.max())[0]
    m = int(margen_s / 0.02)
    ini = max(0, activos[0] - m) * paso
    fin = min(n, activos[-1] + 1 + m) * paso
    return audio[ini:fin]


def transcribir(audio: np.ndarray) -> str:
    """audio: float32 mono 16 kHz. Devuelve la cadena de fonemas del modelo."""
    import torch
    audio = recortar_silencio(audio)
    entrada = _processor(audio, sampling_rate=SR, return_tensors="pt")
    with _lock, torch.inference_mode():
        logits = _model(entrada.input_values).logits
    ids = torch.argmax(logits, dim=-1)
    return _processor.batch_decode(ids)[0]


def transcribir_falso(ipa_esperado: str) -> str:
    """Simula al reconocedor: devuelve el IPA esperado sin aspiración/eyectivas."""
    return " ".join(c for c in ipa_esperado.replace("ˈ", "").replace(".", "") if c not in "ʰʼ")
