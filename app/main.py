import csv
import io
import wave
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

from . import asr
from .compare import comparar
from .ipa_ref import to_ipa

BASE = Path(__file__).resolve().parent.parent
MAX_SEGUNDOS = 10


def cargar_palabras():
    """Lee data/palabras.csv y precalcula el IPA de referencia UNA vez."""
    palabras, sesiones = [], {}
    with open(BASE / "data" / "palabras.csv", encoding="cp1252", newline="") as f:
        for i, fila in enumerate(csv.DictReader(f), start=1):
            nombre = fila["sesion"].strip()
            sesiones.setdefault(nombre, nombre)
            try:
                ipa, error = to_ipa(fila["quechua"].strip()), None
            except ValueError as e:
                ipa, error = "", str(e)
            palabras.append({
                "id": i,
                "quechua": fila["quechua"].strip(),
                "espanol": fila["espanol"].strip(),
                "ipa": ipa,
                "error_ipa": error,
                "sesion_id": nombre,
                "sesion": nombre,
                "tipo": fila["tipo"].strip(),
                "categorias": [c.strip() for c in fila["categorias"].split(";") if c.strip()],
            })
    return palabras, sesiones


PALABRAS, SESIONES = cargar_palabras()


@asynccontextmanager
async def lifespan(app: FastAPI):
    asr.cargar()
    yield


app = FastAPI(title="Pronunciación de quechua cusqueño", lifespan=lifespan)


@app.get("/api/filtros")
def filtros():
    return {
        "sesiones": [{"id": sid, "nombre": n, "total": sum(p["sesion_id"] == sid for p in PALABRAS)}
                     for n, sid in SESIONES.items()],
        "tipos": sorted({p["tipo"] for p in PALABRAS}),
        "categorias": sorted({c for p in PALABRAS for c in p["categorias"]}),
    }


@app.get("/api/palabras")
def palabras(sesion: str | None = None, tipo: str | None = None, categoria: str | None = None):
    res = PALABRAS
    if sesion is not None:
        res = [p for p in res if p["sesion_id"] == sesion]
    if tipo:
        res = [p for p in res if p["tipo"] == tipo]
    if categoria:
        res = [p for p in res if categoria in p["categorias"]]
    return res


def leer_wav(datos: bytes):
    try:
        with wave.open(io.BytesIO(datos)) as w:
            sr, canales, ancho = w.getframerate(), w.getnchannels(), w.getsampwidth()
            frames = w.readframes(w.getnframes())
    except (wave.Error, EOFError):
        raise HTTPException(400, "El audio debe ser un WAV válido.")
    if ancho != 2:
        raise HTTPException(400, "El WAV debe ser de 16 bits.")
    audio = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    if canales > 1:
        audio = audio.reshape(-1, canales).mean(axis=1)
    return audio, sr


@app.post("/api/palabras/{palabra_id}/evaluar")
async def evaluar(palabra_id: int, audio: UploadFile = File(...)):
    palabra = next((p for p in PALABRAS if p["id"] == palabra_id), None)
    if palabra is None:
        raise HTTPException(404, "Palabra no encontrada.")
    if palabra["error_ipa"]:
        raise HTTPException(422, f"No se pudo generar el IPA de referencia: {palabra['error_ipa']}")

    senal, sr = leer_wav(await audio.read())
    if sr != asr.SR:
        raise HTTPException(400, f"El audio debe estar a {asr.SR} Hz (llegó a {sr} Hz).")
    if senal.size > MAX_SEGUNDOS * sr:
        raise HTTPException(400, f"El audio supera {MAX_SEGUNDOS} s.")

    detectado = asr.transcribir_falso(palabra["ipa"]) if asr.MODO_FALSO else asr.transcribir(senal)
    resultado = comparar(palabra["ipa"], detectado)
    resultado.update({"ipa_esperado": palabra["ipa"], "ipa_detectado": detectado})
    return resultado


app.mount("/", StaticFiles(directory=BASE / "static", html=True), name="static")
