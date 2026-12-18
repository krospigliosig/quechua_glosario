import numpy as np
import sounddevice as sd
import torch
from transformers import AutoModelForCTC, AutoProcessor

MODELO = "facebook/wav2vec2-xlsr-53-espeak-cv-ft"
processor = AutoProcessor.from_pretrained(MODELO)
model = AutoModelForCTC.from_pretrained(MODELO).eval()

def grabar(sr=16000):
    bloques = []
    input("Presiona Enter para empezar a grabar...")
    with sd.InputStream(samplerate=sr, channels=1, dtype="float32",
                        callback=lambda d, *_: bloques.append(d.copy())):
        input("Grabando. Presiona Enter para terminar...")
    return np.concatenate(bloques)[:, 0]

def transcribir(audio):
    entrada = processor(audio, sampling_rate=16000, return_tensors="pt")
    with torch.no_grad():
        logits = model(entrada.input_values).logits
    ids = torch.argmax(logits, dim=-1)
    return processor.batch_decode(ids)[0]

while True:
    print(f"[{transcribir(grabar())}]\n")