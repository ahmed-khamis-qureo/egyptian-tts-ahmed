import modal, time, io
image = (modal.Image.debian_slim(python_version="3.11")
  .apt_install("git","ffmpeg","libsndfile1")
  .pip_install("torch","torchaudio", extra_index_url="https://download.pytorch.org/whl/cu121")
  .pip_install("git+https://github.com/k2-fsa/OmniVoice.git","voicetut-tts==0.1.1","fastapi[standard]")
  .run_commands("python -c \"from huggingface_hub import snapshot_download as s; s('mohammedaly22/VoiceTut-TTS'); print('ok')\""))
app = modal.App("voicetut-test", image=image)  # deployed name; endpoint: https://<workspace>--voicetut-test-tts-web.us-east.modal.run

@app.cls(cpu=8, memory=16384, scaledown_window=180, timeout=900)
@modal.concurrent(max_inputs=4)
class TTS:
    @modal.enter()
    def load(self):
        t=time.time()
        from voicetut_tts import VoiceTutTTS
        self.tts = VoiceTutTTS.from_pretrained("mohammedaly22/VoiceTut-TTS", device="cpu", dtype="float32")
        self.load_s = time.time()-t

    @modal.method()
    def gen(self, text, speaker="Hassan"):
        import soundfile as sf
        t=time.time()
        self.tts.synthesize(text, speaker=speaker, output="/tmp/o.wav")
        dt=time.time()-t
        d,sr=sf.read("/tmp/o.wav")
        return {"gen_s":dt,"audio_s":len(d)/sr,"load_s":self.load_s}

    @modal.asgi_app()
    def web(self):
        import soundfile as sf, time, threading, tempfile, os
        from fastapi import FastAPI, UploadFile, File, Form, Request
        from fastapi.responses import Response, JSONResponse
        from fastapi.middleware.cors import CORSMiddleware
        api = FastAPI(docs_url=None, redoc_url=None)
        api.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Gen-Seconds","X-Audio-Seconds"])
        lock = threading.Lock()
        def run(text, language, speed, guidance, normalize, **voice):
            text = (text or "").strip()[:600]
            if not text:
                return JSONResponse({"error": "النص فاضي"}, status_code=400)
            kw = dict(num_step=8, speed=min(1.5, max(0.5, float(speed))), guidance_scale=min(4.0, max(0.5, float(guidance))))
            out = tempfile.mktemp(suffix=".wav")
            with lock:
                t = time.time()
                try:
                    if len(text) > 220:
                        self.tts.synthesize_long(text, out, language=language, normalize=normalize, **voice, **kw)
                    else:
                        self.tts.synthesize(text, language=language, normalize=normalize, output=out, **voice, **kw)
                except Exception as e:
                    return JSONResponse({"error": str(e)[:300]}, status_code=500)
                dt = time.time() - t
            d, sr = sf.read(out); b = open(out, "rb").read(); os.remove(out)
            return Response(b, media_type="audio/wav", headers={"X-Gen-Seconds": "%.2f" % dt, "X-Audio-Seconds": "%.2f" % (len(d)/sr)})
        @api.get("/health")
        def health():
            return {"ok": True}
        @api.post("/tts")
        async def tts_api(request: Request):
            import asyncio, json
            try:
                item = json.loads((await request.body()).decode("utf8"))
            except Exception:
                return JSONResponse({"error": "طلب غير صالح"}, status_code=400)
            return await asyncio.get_event_loop().run_in_executor(None, lambda: run(item.get("text"), item.get("language", "arz"), item.get("speed", 1.0), item.get("guidance", 2.0), bool(item.get("normalize", False)), speaker=item.get("speaker", "Hassan")))
        @api.post("/clone")
        def clone_api(text: str = Form(...), ref_text: str = Form(""), language: str = Form("arz"), speed: float = Form(1.0), guidance: float = Form(2.0), normalize: bool = Form(False), ref: UploadFile = File(...)):
            p = tempfile.mktemp(suffix=".wav")
            open(p, "wb").write(ref.file.read())
            v = dict(ref_audio=p)
            if ref_text.strip(): v["ref_text"] = ref_text.strip()
            try:
                return run(text, language, speed, guidance, normalize, **v)
            finally:
                os.path.exists(p) and os.remove(p)
        return api
