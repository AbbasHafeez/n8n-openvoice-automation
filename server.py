#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
FastAPI server: PDF → Audiobook (XTTS v2, CPU, Sequential)

Endpoints:
- POST /synthesize
    Form-data:
        pdf (file)           : PDF document
        voice (file, optional): Reference voice (mp3/wav/mp4/etc.)
        lang (str, default="en")
        start_page (int, optional, 1-based inclusive)
        end_page (int, optional, 1-based inclusive)
        word_limit (int, optional, use only first N words)
        max_chars (int, default=240)
        silence_ms (int, default=300)
    Returns:
        application/json { "download_url": "/download/<id>.mp3" }

- GET /download/{file_id}
    Stream the generated audiobook.
"""

import uvicorn
import shutil
import logging
import tempfile
from pathlib import Path
from fastapi import FastAPI, UploadFile, Form, File, HTTPException
from fastapi.responses import FileResponse

from pdf_to_voice_clone_short import convert_pdf_to_cloned_audiobook  # import your script above

# --------------------------- Logging ---------------------------
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("audiobook")

# --------------------------- FastAPI ---------------------------
app = FastAPI(title="PDF → Audiobook (XTTS v2)", version="1.0")

OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@app.post("/synthesize")
async def synthesize(
    pdf: UploadFile = File(...),
    voice: UploadFile = File(None),
    lang: str = Form("en"),
    start_page: int = Form(None),
    end_page: int = Form(None),
    word_limit: int = Form(None),
    max_chars: int = Form(240),
    silence_ms: int = Form(300),
):
    log.info(f"Received synthesis request: pdf={pdf.filename}, voice={voice.filename if voice else None}, lang={lang}")

    # Save uploads to tempdir
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        pdf_path = td / "input.pdf"
        with open(pdf_path, "wb") as f:
            f.write(await pdf.read())

        voice_path = None
        if voice:
            voice_path = td / f"voice{Path(voice.filename).suffix}"
            with open(voice_path, "wb") as f:
                f.write(await voice.read())

        out_file = OUTPUT_DIR / f"audiobook_{pdf.filename}_{lang}"
        try:
            final = convert_pdf_to_cloned_audiobook(
                pdf_path=pdf_path,
                voice_ref_path=voice_path,
                out_path=out_file,
                start_page=start_page,
                end_page=end_page,
                word_limit=word_limit,
                lang=lang,
                max_chars=max_chars,
                silence_ms=silence_ms,
                progress_fn=lambda i, t, m: log.info(f"[{i}/{t}] {m}"),
            )
        except Exception as e:
            log.exception("Synthesis failed")
            raise HTTPException(status_code=500, detail=str(e))

    file_id = final.name
    log.info(f"Synthesis complete: {final}")
    return {"download_url": f"/download/{file_id}"}


@app.get("/download/{file_id}")
async def download(file_id: str):
    path = OUTPUT_DIR / file_id
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    log.info(f"Download: {path}")
    return FileResponse(path, filename=path.name)


# --------------------------- Entrypoint ---------------------------
if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
