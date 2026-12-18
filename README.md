---
title: Simi
emoji: 🗣️
sdk: docker
app_port: 7860
---

# Simi: pronunciación de quechua cusqueño

## Instalar y correr
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Abre http://localhost:8000 (el micrófono solo funciona en localhost o HTTPS).
La primera vez se descarga el modelo `facebook/wav2vec2-xlsr-53-espeak-cv-ft` (~1,2 GB).

Para probar la interfaz sin descargar el modelo: `ASR_FAKE=1 uvicorn app.main:app --reload`
(simula un reconocedor que devuelve el IPA esperado sin aspiración/eyectivas).

## Agregar vocabulario
Edita `data/palabras.csv` (columnas: sesion, tipo, categorias separadas por `;`, quechua, espanol).
El IPA se calcula al iniciar el servidor con `app/ipa_ref.py`.

## Ajustar el feedback
`app/compare.py`: umbrales (`UMBRAL_*`), equivalencias (`EQUIV`) y sustituciones "casi correctas" (`CERCANOS`).
