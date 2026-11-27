# Ahmed Khamis TTS (Egyptian Arabic text to speech)

Static web site plus a small backend that runs the VoiceTut-TTS model on Modal (CPU, 8 steps, free credits).
Live site: https://ahmed-khamis-qureo.github.io/egyptian-tts-ahmed/
Repository: https://github.com/ahmed-khamis-qureo/egyptian-tts-ahmed
Project by Ahmed Khamis. Built on VoiceTut-TTS by Mohammed Aly (Apache-2.0), see `credits.html`, `LICENSE`, `NOTICE`.

## Structure
```
index.html (voices and cloning tabs in one page), credits.html, speakers.js, clone.html (redirect to the clone tab)   site (GitHub Pages serves the repo root)
spk_XX_*.mp3                                         sample clip for each of the 19 stock voices
backend/modal_app.py                                 Modal app: loads the model, serves POST /tts, POST /clone, GET /health (CORS open)
backend/requirements.txt                             what the Modal image installs
inference/voicetut_tts/                              vendored VoiceTut-TTS library v0.1.1 (unmodified) + its LICENSE
LICENSE, NOTICE                                      Apache-2.0 and attribution
```

## Model weights
The weights (about 2.45 GB) are not in this repository because GitHub does not allow files that large.
They download automatically from Hugging Face (`mohammedaly22/VoiceTut-TTS`) when the Modal image is built:
https://huggingface.co/mohammedaly22/VoiceTut-TTS

## Deploy the backend (Modal, free plan, no card for CPU)
1. Create a Modal account (https://modal.com) and install the CLI: `pip install modal`
2. Log in: `modal token new` (this stores a token on your machine only, never commit it).
3. Deploy: `modal deploy backend/modal_app.py`. The first build downloads the model into the image.
4. Modal prints the endpoint URL (`https://<workspace>--voicetut-test-tts-web.us-east.modal.run`). Put it in `index.html` as `const M="..."`.
5. Push the site files to the `main` branch; GitHub Pages redeploys in about one minute.

Settings in `modal_app.py`: 8 CPU cores, 16 GB RAM, `num_step=8`, container sleeps after 180 s idle (`scaledown_window`).
GPU is not used: Modal asks for a payment method before GPU functions.

## Measured numbers (free CPU, 8 cores, 8 steps, about 5.5 s of audio)
- Generation: about 11 to 23 s warm (real time factor 2 to 4).
- First request after idle: about 40 to 100 s (container start plus model load).
- Cost: about $0.0005 per second of running container (8 cores plus 16 GB), so a 20 s clip is about $0.003. Free credits: $30 per month.

## API
- `POST /tts` body (text/plain containing JSON): `{"text": "...", "speaker": "Hassan", "language": "arz", "speed": 1.0, "guidance": 2.0, "normalize": false}` returns `audio/wav`.
- `POST /clone` multipart form: `ref` (wav), `text`, `ref_text` (optional), `language`, `speed`, `guidance`, `normalize`. Returns `audio/wav`.
- Response headers `X-Gen-Seconds` and `X-Audio-Seconds`.

## Voice cloning rule
Clone only your own voice or a voice whose owner agreed. Do not publish cloned voices of other people.

## No secrets
No tokens or keys are stored in this repository. Modal credentials live on your machine in `~/.modal.toml`.
